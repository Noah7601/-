#!/usr/bin/env python3
"""기기의 Claude Code 스킬을 스캔해 <out>/<기기명>.json 으로 저장한다 (읽기 전용).

사용: python3 skillmap/scan.py [--device 이름] [--project-root 경로 ...] [--out inventory|-]
  --out -  : 파일 대신 stdout에 JSON 출력 (쓰기가 막힌 샌드박스용)

kind 분류:
  user         ~/.claude/skills/*
  plugin       ~/.claude/plugins/cache/<마켓>/<플러그인>/<버전>/ 아래 (플러그인별 최신 버전만, 이전 버전은 stale_plugin_versions에 기록)
  marketplace  ~/.claude/plugins/marketplaces/ 아래 (미러 사본: 개별 행 없이 marketplace_mirrors에 마켓별 개수만 기록)
  archive      경로에 'archive' 가 들어간 폴더 (백업본)
  project      --project-root 아래 **/.claude/skills/*
경로의 홈 디렉터리는 '~' 로 마스킹한다.
"""
import argparse, hashlib, json, os, platform, re, socket, sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", ".venv", "venv", "__pycache__", "Library", "Applications"}
CACHE_RE = re.compile(r"/\.claude/plugins/cache/([^/]+)/([^/]+)/([^/]+)/")


def dir_hash(d: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(x for x in d.rglob("*") if x.is_file()):
        h.update(str(p.relative_to(d)).encode())
        try:
            h.update(p.read_bytes())
        except OSError:
            h.update(b"<unreadable>")
    return h.hexdigest()[:12]


def parse_front(md: Path):
    name = desc = ""
    try:
        text = md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return name, desc
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            if line.startswith("name:"):
                name = line.split(":", 1)[1].strip().strip("\"'")
            elif line.startswith("description:"):
                desc = line.split(":", 1)[1].strip().strip("\"'")
    return name, desc[:160]


def classify(path: str, default_kind: str) -> str:
    low = path.lower()
    if "/.claude/plugins/marketplaces/" in path:
        return "marketplace"
    if "/.claude/plugins/cache/" in path:
        return "plugin"
    if "archive" in low:
        return "archive"
    return default_kind


def mask_path(full: str, home: str) -> str:
    """홈 경로는 '~', 그 밖에 사용자명과 정확히 일치하는 경로 구성요소는 '<user>' 로 바꾼다."""
    p = full.replace(home, "~", 1) if full.startswith(home) else full
    user = re.escape(Path(home).name)
    return re.sub(rf"(?<=/){user}(?=/|$)", "<user>", p)


def entry(md: Path, default_kind: str, home: str):
    d = md.parent
    name, desc = parse_front(md)
    files = [p for p in d.rglob("*") if p.is_file()]
    full = str(d)
    return {
        "name": name or d.name,
        "kind": classify(full, default_kind),
        "path": mask_path(full, home),
        "description": desc,
        "files": len(files),
        "modified": datetime.fromtimestamp(max((p.stat().st_mtime for p in files), default=0), timezone.utc).strftime("%Y-%m-%d"),
        "hash": dir_hash(d),
        "symlink": d.is_symlink(),
        "_full": full,
    }


def walk(root: Path, default_kind: str, must_contain: str, home: str):
    out = []
    if not root.exists():
        return out
    for cur, dirs, files in os.walk(root, followlinks=False):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        if "SKILL.md" in files and must_contain in Path(cur).parent.as_posix():
            out.append(entry(Path(cur) / "SKILL.md", default_kind, home))
    return out


def ver_key(v: str):
    return (tuple(int(x) for x in re.findall(r"\d+", v)), v)


def keep_latest_plugin_versions(skills):
    """cache/<마켓>/<플러그인>/<버전> 중 플러그인별 최신 버전만 남긴다."""
    versions = defaultdict(set)
    for s in skills:
        m = CACHE_RE.search(s["_full"])
        if s["kind"] == "plugin" and m:
            versions[(m.group(1), m.group(2))].add(m.group(3))
    latest = {k: max(v, key=ver_key) for k, v in versions.items()}
    kept, stale = [], defaultdict(set)
    for s in skills:
        m = CACHE_RE.search(s["_full"])
        if s["kind"] == "plugin" and m:
            k = (m.group(1), m.group(2))
            if m.group(3) != latest[k]:
                stale[f"{k[0]}/{k[1]}"].add(m.group(3))
                continue
        kept.append(s)
    return kept, {k: sorted(v, key=ver_key) for k, v in sorted(stale.items())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default=socket.gethostname().split(".")[0])
    ap.add_argument("--project-root", action="append", default=[])
    ap.add_argument("--out", default="inventory")
    a = ap.parse_args()
    home_p = Path.home()
    home = str(home_p)
    skills = []
    skills += walk(home_p / ".claude" / "skills", "user", "skills", home)
    skills += walk(home_p / ".claude" / "plugins", "plugin", "skills", home)
    for r in a.project_root:
        skills += walk(Path(r).expanduser(), "project", ".claude/skills", home)
    seen, uniq = set(), []
    for s in skills:
        if s["_full"] not in seen:
            seen.add(s["_full"]); uniq.append(s)
    kept, stale = keep_latest_plugin_versions(uniq)
    mirrors = defaultdict(int)  # 마켓플레이스 미러는 행 대신 마켓별 개수만 기록
    rows = []
    for s in kept:
        if s["kind"] == "marketplace":
            mirrors[s["path"].split("/.claude/plugins/marketplaces/")[-1].split("/")[0]] += 1
        else:
            s.pop("_full")
            rows.append(s)
    kept = rows
    data = {
        "device": a.device,
        "os": f"{platform.system()} {platform.release()}",
        "scanned_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "stale_plugin_versions": stale,
        "marketplace_mirrors": dict(sorted(mirrors.items())),
        "skills": sorted(kept, key=lambda s: (s["name"], s["path"])),
    }
    if a.out == "-":
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    f = out / f"{a.device}.json"
    f.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    n_stale = sum(len(v) for v in stale.values())
    print(f"{a.device}: {len(kept)}개 스킬 (이전 플러그인 버전 {n_stale}개 제외) -> {f}")


if __name__ == "__main__":
    sys.exit(main())
