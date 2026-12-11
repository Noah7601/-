# skillmap — 기기별 스킬 위치·버전 지도

## 흐름
1. 각 기기에서 `scan.py` 실행 → `inventory/<기기명>.json`
2. 이 레포에 commit·push (기기별 파일이라 충돌 없음)
3. 아무 기기에서 pull 후 `report.py` 실행 → `SKILLS.md` (Notion에 그대로 붙여넣기)

## Mac 명령
```
python3 skillmap/scan.py --device macbook --project-root ~/Projects
git add inventory && git commit -m "scan macbook" && git push
git pull && python3 skillmap/report.py
```

## 스캔 범위
| 종류 | 경로 | 처리 |
|---|---|---|
| user | `~/.claude/skills/*/SKILL.md` | 그대로 기록 |
| plugin | `~/.claude/plugins/cache/<마켓>/<플러그인>/<버전>/…/skills/*` | 플러그인별 최신 버전만, 이전 버전은 개수만 기록 |
| marketplace | `~/.claude/plugins/marketplaces/…` | 미러 사본이라 마켓별 개수만 기록 |
| archive | 경로에 `archive`가 들어간 폴더 | 비교 대상에서 제외, 참고 표로 분리 |
| project | `--project-root` 아래 `**/.claude/skills/*/SKILL.md` | 그대로 기록 |

경로는 홈을 `~`, 사용자명을 `<user>`로 마스킹합니다.

## 판정
- 해시 = 스킬 폴더 전체 파일 내용의 SHA-256 앞 12자. 같으면 동일 스킬.
- ⚠️ 기기 간 해시 다름(버전 불일치), 🔀 한 기기 안에서만 내용 다름, 🔁 같은 기기 중복, ✅ 동일, 1️⃣ 단일.

## 파일 쓰기가 막힌 샌드박스(클라우드 세션에서 원격 연결한 Mac 등)
`--out -` 로 stdout에 JSON을 출력하거나, 쓰기 허용 폴더를 `--out`에 지정하세요.

## 주의
- `inventory/*.json`에 프로젝트 폴더명 등 로컬 경로가 들어갑니다(홈·사용자명은 마스킹). 레포가 private인지 확인하세요.
- claude.ai 계정 스킬·Notion 스킬은 로컬 파일이 아니라 스캔 대상이 아닙니다 (미지원).
