# Tasks

## 1. 레거시 PRD 및 구형 스킬 정리

- [x] 1.1 레거시 PRD 디렉토리(`tasks/prd-*.md` 6종 및 `tasks/`)를 삭제하고 워킹 트리에서 제거되었음을 확인한다.
- [x] 1.2 구형 PRD 작성 스킬(`.agents/skills/prd/`)을 삭제하고 `.agents/skills/` 내 잔여 참조가 없는지 확인한다.
- [x] 1.3 `AGENTS.md`에서 `tasks/` 디렉토리, 레거시 `tasks/prd-*.md` 가이드, `.agents/skills/prd/SKILL.md` 행을 제거하고 문서 내 끊어진 참조가 없는지 검증한다.

## 2. 베이스라인 도메인 스펙 동기화 및 검증

- [x] 2.1 5개 핵심 도메인(`krx-data-and-indicators`, `market-dashboard`, `rs-dashboard`, `rs-stock-drawer`, `woo-trading-strategies`) 명세를 `openspec/specs/` 메인 스펙으로 동기화하고 `openspec validate --specs --strict` 통과를 확인한다.
- [x] 2.2 전체 OpenSpec 변경 및 스펙 상태(`openspec validate --all --strict` 및 `openspec doctor`)를 실행해 오류·경고가 0건임을 확인한다.

## Workflow follow-up

- 모든 태스크 완료 후 `bootstrap-baseline-specs` 변경을 `openspec/changes/archive/`로 아카이브하고 `openspec validate --all --archived --strict`로 최종 검증한다.
