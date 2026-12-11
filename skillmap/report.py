#!/usr/bin/env python3
"""inventory/*.json 을 합쳐 SKILLS.md (Notion 붙여넣기용 표)를 만든다.
사용: python3 skillmap/report.py [--inv inventory] [--out SKILLS.md]
활성 스킬(user/plugin/project)만 비교하고, marketplace/archive는 참고 섹션으로 분리한다.
"""
import argparse, json
from collections import Counter, defaultdict
from pathlib import Path

ACTIVE = ("user", "plugin", "project")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inv", default="inventory")
    ap.add_argument("--out", default="SKILLS.md")
    a = ap.parse_args()
    devs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(a.inv).glob("*.json"))]
    by_name = defaultdict(list)
    side = defaultdict(list)
    for d in devs:
        for s in d["skills"]:
            (by_name if s["kind"] in ACTIVE else side)[s["name"]].append((d["device"], s))

    L = ["# 스킬 지도", ""]
    L += ["## 기기 요약", "",
          "| 기기 | OS | user | plugin | project | marketplace | archive | 제외된 이전 플러그인 버전 | 스캔 시각 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for d in devs:
        c = Counter(s["kind"] for s in d["skills"])
        stale = sum(len(v) for v in d.get("stale_plugin_versions", {}).values())
        mirrors = sum(d.get("marketplace_mirrors", {}).values())
        L.append(f"| {d['device']} | {d['os']} | {c['user']} | {c['plugin']} | {c['project']} | "
                 f"{mirrors} | {c['archive']} | {stale} | {d['scanned_at']} |")

    L += ["", "## 활성 스킬 현황", "",
          "상태: ✅ 모든 사본 동일 / ⚠️ 기기 간 버전 불일치(해시 다름) / 🔀 한 기기 안에서만 내용 다름 / 🔁 같은 기기에 중복 / 1️⃣ 단일 사본", "",
          "| 스킬 | 상태 | 위치 (기기: 종류 · 해시 · 수정일 · 경로) |", "|---|---|---|"]
    issues = []
    for name in sorted(by_name):
        items = by_name[name]
        hashes = {s["hash"] for _, s in items}
        per_dev = Counter(dv for dv, _ in items)
        if len(hashes) > 1 and len(per_dev) == 1:
            st = "🔀 같은 기기 내 내용 다름"
            issues.append(f"- 🔀 `{name}`: 한 기기 안에서 위치별 내용이 다름 (예: 플러그인 내 `.openclaw/skills` 변형). 기기 간 불일치 아님")
        elif len(hashes) > 1:
            st = "⚠️ 버전 불일치"; issues.append(f"- ⚠️ `{name}`: 해시 {len(hashes)}종 ({', '.join(sorted(hashes))})")
        elif any(c > 1 for c in per_dev.values()):
            st = "🔁 중복"
            dup = [dv for dv, c in per_dev.items() if c > 1]
            issues.append(f"- 🔁 `{name}`: {', '.join(dup)} 에 {max(per_dev.values())}곳 중복 (내용 동일)")
        elif len(items) == 1:
            st = "1️⃣ 단일"
        else:
            st = "✅ 동일"
        where = "<br>".join(f"{dv}: {s['kind']} · `{s['hash']}` · {s['modified']} · {s['path']}" for dv, s in items)
        L.append(f"| {name} | {st} | {where} |")

    L += ["", "## 조치 필요", ""] + (issues or ["- 없음"])

    stale_lines = []
    for d in devs:
        for k, v in d.get("stale_plugin_versions", {}).items():
            stale_lines.append(f"- {d['device']} · `{k}`: 이전 버전 {len(v)}개 ({v[0]} … {v[-1]})")
    L += ["", "## 정리 후보 (목록만, 삭제는 직접 판단)", "", "### 오래된 플러그인 캐시 버전", ""]
    L += stale_lines or ["- 없음"]
    L += ["", "### 마켓플레이스 미러 (개수만, 비교 대상 아님)", ""]
    mir = [f"- {d['device']} · {k}: {v}개" for d in devs for k, v in d.get("marketplace_mirrors", {}).items()]
    L += mir or ["- 없음"]
    L += ["", "### 보관본 (비교 대상 아님)", ""]
    if side:
        L += ["| 스킬 | 종류 | 기기 | 경로 |", "|---|---|---|---|"]
        for name in sorted(side):
            for dv, s in side[name]:
                L.append(f"| {name} | {s['kind']} | {dv} | {s['path']} |")
    else:
        L.append("- 없음")
    Path(a.out).write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"{len(devs)}대, 활성 스킬 {len(by_name)}종 -> {a.out}")


if __name__ == "__main__":
    main()
