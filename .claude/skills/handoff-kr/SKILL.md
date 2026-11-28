---
name: handoff-kr
version: 1.2.0
description: |
  작업 인수인계(handoff) 문서를 한국어로 작성하는 스킬. 받는 쪽(다른 세션·에이전트·작업자)이 문서만 보고 바로 착수할 수 있게 만든다.
  Use when 사용자가 "handoff-kr", "인수인계 문서", "다음 세션에 넘겨줘", "조사 결과를 실행 담당에게 넘겨줘", "작업 이관"을 요청할 때.
  Assumption Registry, Risk Register, Human-in-the-loop 승인 게이트를 표준 항목으로 포함한다.
metadata:
  version: 1.2.0
  target: claude-generic
  derived_from: https://github.com/jzOcb/agent-handoff-skill (handoff-claude v1.0.0, MIT)
---

# Handoff-KR (인수인계 문서)

목표: 받는 쪽이 목표·범위·완료 기준을 다시 묻지 않고 바로 실행할 수 있는 문서.

## 필수 항목
| 항목 | 내용 |
|---|---|
| Task | 무엇을 하는가 (한 문장 결론부터) |
| Context | 왜 하는가, 지금까지의 상태 |
| Scope | Do / Don't — Don't 는 반드시 1개 이상 |
| Acceptance Criteria | 검증 가능한 체크박스. "잘", "최적화" 같은 표현 금지, 수치·명령·파일로 확인 가능해야 함 |
| Resources | 파일 경로, 링크, 브랜치, 데이터 위치 |
| Assumption Registry | 확인되지 않은 전제 — ID, 내용, 상태(검증됨/미검증/추측), 근거, 틀릴 경우 영향 |
| Risk Register | ID, 리스크, 가능성(H/M/L), 영향(H/M/L), 대응, 담당 |
| Approval Gates | 사람이 승인해야 진행 가능한 지점 — 단계, 승인 조건, 승인자, 상태 |

## 리스크 점수 규칙
- 점수 = 가능성 × 영향, H=3 / M=2 / L=1 (범위 1~9)
- 6 이상 (H×M, M×H, H×H): Approval Gate 필수 등록, 해당 Plan 단계에 게이트 ID 표기
- 3~4: 대응 방안과 담당 필수
- 1~2: 기록만
- Risk Register 를 점수 내림차순으로 정렬한다.

## 선택 항목 (필요할 때만)
Research Summary, Plan, Constraints, Priority / Deadline, Metric Dictionary, Change Log(버전), Notes

## 절차
1. `assets/template.md` 로 초안을 시작한다.
2. 필수 항목을 짧은 문장으로 채운다 (항목당 3~8줄).
3. 대화에서 확인되지 않은 수치·사실은 Assumption Registry 로 옮기고 상태를 "미검증" 또는 "추측"으로 표시한다. 본문에 사실처럼 쓰지 않는다.
4. 되돌리기 어려운 작업(배포, 삭제, 발주, 외부 발송, 비용 집행)은 Approval Gates 에 등록한다.
5. 자체 점검 (하나라도 아니면 수정):
   - [ ] 받는 쪽이 목표·범위·완료 기준을 묻지 않아도 되는가
   - [ ] Don't 가 있는가
   - [ ] 모든 Acceptance Criteria 가 검증 가능한가
   - [ ] 미검증 전제가 본문에 사실로 섞여 있지 않은가
   - [ ] 승인이 필요한 작업이 게이트 없이 Plan 에 들어가 있지 않은가
   - [ ] 점수 6 이상 리스크가 모두 게이트와 연결됐는가
6. 저장 위치를 사용자에게 알린다. 따로 지정이 없으면 작업 디렉터리의 `HANDOFF.md`.

## 작성 규칙
- 결론 먼저, 배경은 나중에.
- 명사형·개조식 문장 사용.
- 대화 기록을 통째로 붙여 넣지 않는다. 필요한 결정과 근거만 요약한다.
- 비밀값(API 키, 비밀번호)은 넣지 않는다. 위치만 적는다.

## 예시 요청
- "이 작업 인수인계 문서 만들어줘"
- "조사 끝났으니 실행 담당에게 넘길 handoff 작성해줘"
- "다음 세션이 이어서 할 수 있게 정리해줘"
