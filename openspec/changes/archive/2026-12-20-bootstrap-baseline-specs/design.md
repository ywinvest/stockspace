# Design

## Context

기존 `tasks/` 디렉토리에는 2026년 5월~11월 사이에 작성된 6개의 PRD(`prd-rs-dashboard.md`, `prd-market-dashboard.md`, `prd-rs-drawer.md`, `prd-woo-strategies.md`, `prd-architecture-refactoring.md`, `prd-new-high-indicator.md`)가 존재합니다. 이 중 초기 문서들은 현재 폐기된 기술 스택(Turso DB, 루트 레벨 `routes/` 디렉토리 등)을 기술하고 있으며, 이후 반영된 통합 신고가 배지(`ATH`/`52WH`), 모바일 스와이프 View Transitions 네비게이션, 최신 `woo1`/`woo2` 전략 파라미터는 단일 명세로 통합되어 있지 않습니다. 동기 및 배경은 `proposal.md`를 참조합니다.

## Goals / Non-Goals

**Goals:**
- 현행 코드베이스(`main` 브랜치)의 실제 동작을 기준으로 5개 도메인 명세를 OpenSpec 표준 구조(`openspec validate --strict` 통과 기준)로 수립하고 `openspec/specs/`에 동기화 후 아카이브합니다.
- 레거시 `tasks/prd-*.md` 및 `.agents/skills/prd/`를 완전히 제거하여 에이전트 컨텍스트 오염을 방지합니다.

**Non-Goals:**
- 애플리케이션 소스코드, 데이터베이스 스키마, 배포 설정 변경은 포함하지 않습니다.

## Decisions

1. **과거 PRD 1:1 변환 대신 현행 도메인(Capability) 단위 재구성**
   - **결정**: 6개 시계열 PRD를 그대로 옮기지 않고, 현행 코드와 교차 검증하여 지속 가능한 5개 기능 도메인(`krx-data-and-indicators`, `market-dashboard`, `rs-dashboard`, `rs-stock-drawer`, `woo-trading-strategies`)으로 통합합니다.
   - **대안 검토**: 과거 PRD 6개를 각각 `openspec/changes/archive/` 내 개별 Change로 역변환하는 방안도 검토했으나, 이미 폐기된 설계(Turso DB 등)를 재작성해야 하고 현행 진실 공급원 구축이라는 본래 목적 대비 불필요한 복잡도를 유발하므로 기각했습니다.

2. **아키텍처 리팩터링 PRD(`prd-architecture-refactoring.md`)의 역할 분리**
   - **결정**: 디렉토리 구조(`app/core/`, `app/crud/`, `app/api/`) 및 코딩 컨벤션은 이미 `AGENTS.md`에 영구 규칙으로 반영되어 있으므로 별도 기능 스펙으로 중복 작성하지 않습니다.
   - **근거**: OpenSpec의 `specs/`는 외부에서 관찰 가능한 시스템·도메인 동작 계약(Behavior Contract)을 다루고, 코드 레이어 규칙은 `AGENTS.md`가 담당하는 것이 역할 분리에 부합합니다.

3. **레거시 `tasks/` 및 `prd` 스킬 완전 삭제**
   - **결정**: 별도 백업 폴더(`tasks/archive/`)를 두지 않고 `tasks/` 디렉토리와 `.agents/skills/prd/`(및 `.agents/skills/README.md`, `AGENTS.md` 내 관련 언급)를 삭제합니다.
   - **근거**: 과거 PRD 원본은 Git 커밋 히스토리에 보존되며, 워킹 트리에 구버전 문서가 남아 있으면 코드 검색 시 에이전트가 폐기된 스펙을 참조할 위험이 있습니다.

## Risks / Trade-offs

- **[코드와 초기 베이스라인 명세 간 미세 불일치 위험]** → 작성 전 수집 스크립트(`scripts/`, `rs.py`), Tinybird 파이프(`tinybird/`), 웹 백엔드·템플릿(`app/`), 퀀트 전략(`woo1.py`, `woo2.py`) 실제 코드를 전수 대조하여 수식·임계값·필드명을 검증합니다.
- **[`openspec validate --strict` 형식 제약 위반 위험]** → 각 Requirement 본문을 500자 이하 및 `SHALL`/`MUST` 포함 형태로 유지하고, 모든 Scenario를 `#### Scenario:` + `WHEN`/`THEN` 형식으로 작성한 뒤 아카이브 전후 CLI strict 검증을 수행합니다.
