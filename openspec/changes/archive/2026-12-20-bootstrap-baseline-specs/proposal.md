# Proposal

## Why

현재 `stockspace`의 기능 명세는 과거 작업 시점별로 작성된 `tasks/prd-*.md` 6개 파일에 파편화되어 있으며, 초기 MVP 기준의 폐기된 기술 스택(Turso DB 등) 및 리팩터링 이전 경로와 현행 구현(`app/` SSR 구조, Tinybird 분석 엔진, `ATH`/`52WH` 신고가 배지, 모바일 스와이프 네비게이션, 최신 `woo1`/`woo2` 전략) 간에 스펙 드리프트가 발생해 있습니다. OpenSpec 도입 직후 현행 시스템 동작을 기준으로 단일 진실 공급원(`openspec/specs/`)을 정립하고 레거시 `tasks/prd-*.md` 및 `prd` 스킬을 제거함으로써, 향후 모든 기능 변경이 일관된 최신 도메인 명세 위에서 이루어지도록 합니다.

## What Changes

- 현행 코드베이스와 기존 6개 PRD를 전수 대조하여 5개 핵심 도메인(`krx-data-and-indicators`, `market-dashboard`, `rs-dashboard`, `rs-stock-drawer`, `woo-trading-strategies`)의 OpenSpec 베이스라인 명세(`openspec/specs/<capability>/spec.md`)를 수립합니다.
- 구버전 스펙 드리프트를 유발하는 레거시 `tasks/` 디렉토리(`tasks/prd-*.md` 6개 파일) 및 `.agents/skills/prd/` 스킬을 삭제합니다.
- `AGENTS.md`에서 레거시 `tasks/` 및 `prd` 스킬 참조를 제거하고 OpenSpec 단일 SDD 체계로 문서를 정리합니다.
- **Non-Goals (범위 외)**:
  - 애플리케이션 런타임 코드(`scripts/`, `tinybird/`, `app/`, `woo1.py`, `woo2.py`)의 비즈니스 로직이나 UI 동작은 변경하지 않습니다.
  - 이미 `AGENTS.md`에 아키텍처 불변 규칙으로 정의된 디렉토리 레이어 구조(`prd-architecture-refactoring.md`)는 별도 기능 스펙으로 중복 생성하지 않습니다.

## Capabilities

### New Capabilities
- `krx-data-and-indicators`: KRX 지수·종목·수정주가 일일/벌크/백필 수집 파이프라인, Tinybird 데이터소스/파이프 계약, 상대강도(`rs`, `rs_1m`~`rs_12m`), 이동평균(`ma5`~`ma240`), 전일 고가 기준 최고가(`prev_high_52w`, `prev_high_all_time`) 및 신고가 돌파(`is_52w_high`, `is_all_time_high`) 산출 규칙
- `market-dashboard`: 시장 상태 대시보드(`/`, `/market`, `/api/market`), KOSPI/KOSDAQ 시장 신호 판정, 시장별 RS Top 5 및 등락률 대장주 표시, 모바일 스와이프(View Transitions) 네비게이션 및 엣지 캐싱
- `rs-dashboard`: 종목 상대강도 대시보드(`/rs`, `/api/rs`), 날짜별 조회, 통합 돌파 배지(`ATH`/`52WH`), Alpine.js 기반 클라이언트 필터링(검색·시장·신고가·이동평균 등) 및 정렬
- `rs-stock-drawer`: 종목 상세 슬라이드오버 드로어 UI, 차트 영역 및 전체 기술적 지표 그리드, 52주/역사적 최고가 및 종가 대비 돌파·괴리율 표시
- `woo-trading-strategies`: 한국 주식 대상 자동화 퀀트 트레이딩 전략(`woo1` 단기 돌파, `woo2` 신고가 추세 추종), 백테스팅 모듈(`woo1_backtest`, `woo2_backtest`), 일일 슬랙 리포트 워크플로우

### Modified Capabilities

## Impact

- **영향받는 시스템 레이어**:
  - **스펙 및 에이전트 문서 레이어 (`openspec/`, `AGENTS.md`, `.agents/skills/`, `tasks/`)**: `openspec/specs/` 내 5개 도메인 명세 신규 생성 및 변경 이력 아카이브, `tasks/` 및 `.agents/skills/prd/` 삭제, `AGENTS.md` 업데이트.
  - **런타임 코드 레이어 (`scripts/`, `tinybird/`, `app/models.py` & `app/crud/`, `app/templates/`)**: 코드 변경 없음 (현행 구현 동작을 명세로 역추출·고정).
