# 범용화 계획 (A안 — 셀프호스팅 템플릿)

> "각자 자기 계정에 설치해서 쓸 수 있게" 만드는 방향. 지금 설계(STEP1~7)는 SCOBYISLAND 계정에 값이 그대로 박혀있어 — 이걸 변수로 빼내면 된다.

## 결론
**가능하다. 근데 순서가 중요하다.** 검증 안 된 설계를 먼저 일반화하면 나중에 또 고쳐야 한다. **먼저 본인 것(M0~M7)으로 실제로 한번 끝까지 돌려서 검증** → 그다음에 템플릿화하는 게 맞다. 지금은 "나중에 변수로 빼내기 쉽게" 구조만 맞춰두는 정도로 준비.

## 지금 하드코딩된 것 (= 템플릿화 시 변수가 될 것들)

| 변수명 | 설명 | 지금 값 (SCOBYISLAND) |
|---|---|---|
| `notion_workspace_id` | Notion 워크스페이스 | `89be1820-978a-4364-b16c-3eefdf99d820` |
| `notion_container_page_id` | "PLAUD Ledger" 컨테이너 페이지 | `4128d309-896b-81f9-9830-f0e3426f9e04` |
| `notion_db.recordings/projects/people/decisions/tasks/templates` | 6개 DB data source id | STEP2 생성 결과 각각 |
| `drive_root_folder_id` | Drive "PLAUD Ledger" 루트 폴더 | `1PmVXihV6bpq6xLwMdgL5gH6pNLob596s` |
| `account_email` | Notion/Drive 계정 | `scobyisland@gmail.com` |
| `whisper_model` | large-v3 / large-v3-turbo | `large-v3` |
| `router_confidence_threshold` | 이 미만이면 General Meeting 강제전환 | `0.6` |
| `review_confidence_threshold` | 이 미만이면 Needs Review | `0.7` |
| `timezone` | n8n/날짜 처리 기준 | `Asia/Seoul` |

**변수화할 필요 없는 것**: Recording/Decision/Task ID 접두사(`REC-`/`DEC-`/`TASK-`), 9종 Recording Type 목록, Committed/Suggested 판정 규칙, JSON Schema 구조 — 이건 보편적이라 사용자마다 다를 이유가 없음.

**이미 자동으로 범용인 것**: PLAUD 계정 연결 — MCP가 OAuth 방식이라 사용자가 본인 계정으로 로그인하면 그만. 추가 작업 불필요.

## 셋업 스크립트 (향후 — 지금 내가 손으로 한 MCP 호출들을 재사용 가능하게)
신규 사용자가 실행할 스크립트 하나:
1. 자기 Notion에 6개 DB + 컨테이너 페이지 생성 (지금 STEP2에서 수동으로 한 걸 스크립트화)
2. 자기 Drive에 루트 폴더 생성 (STEP3를 스크립트화)
3. 생성된 ID들을 `config.json`에 자동 기록
4. n8n 워크플로우가 이 `config.json`을 읽어서 노드 파라미터를 채움 (하드코딩 대신)

## 향후 리포 구조
```
/docs            지금 있는 설계 문서 (왜 이렇게 만들었는지 레퍼런스로 유지)
/setup           신규 사용자 온보딩 스크립트 (위 1~3)
/n8n-workflows   워크플로우 export(.json), config.json 참조
config.example.json
README.md        일반 사용자용 설치 가이드
```

## 다음 액션
- [ ] (지금) M0~M7로 본인 계정 기준 실제 검증 — 템플릿화는 그 다음
- [ ] 검증 끝나면 위 config 변수들을 n8n 워크플로우에 실제로 반영하고 셋업 스크립트 작성
