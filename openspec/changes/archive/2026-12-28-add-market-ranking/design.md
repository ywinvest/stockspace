# Design: `시장 > 랭킹` (`add-market-ranking`)

## Context

`stockspace`는 향후 `시장 → 섹터 → 종목` Top-Down 3축 내비게이션을 지향하며, 현재는 `시장`과 `종목` 2개 도메인으로 운영 중입니다. 기존 `시장` 도메인(`/market`)은 `시장 현황` 단일 탭만 제공하고 있으며, 거래대금·거래량·시가총액·등락률·RS 등 다양한 기준으로 시장 전체를 빠르게 훑어볼 수 있는 간략 랭킹 화면이 필요합니다.

본 설계는 기존 데이터소스(`krx_daily_stocks`, `krx_daily_adjusted_stocks`) 스키마 변경 없이 신규 Tinybird 분석 파이프 1개, FastAPI SSR/HTMX 라우트, 그리고 모바일 우선 3열 압축 테이블 + 기존 `Stock Drawer` 재사용 구조로 `시장 > 랭킹`을 구현하는 방법을 정의합니다.

## Goals / Non-Goals

- **Goals**:
  - `시장` 도메인 공통 서브 네비게이션(`partials/market/_subnav.html`)과 데스크톱 `시장` 드롭다운 도입
  - `RS`(기본) · `거래대금` · `상승` · `하락` · `거래량` · `시가총액` 6개 기준 × `전체` · `코스피` · `코스닥` 시장 구분별 Top 50 간략 랭킹 제공
  - HTMX 부분 갱신(`/partials/markets/ranking`)과 차등 엣지 캐싱 적용, 기준일(`date`)·`tab`·`market` 상태 상호 유지
  - 모든 기준 탭에서 `RS` 및 신고가(`ATH`/`52WH`) 배지를 함께 노출하여 추세추종 플랫폼 정체성 유지
  - 행 클릭 시 기존 `partials/stock/stock_drawer.html`을 서버 재요청 없이 즉시 오픈
- **Non-Goals**:
  - `scripts/` 수집 파이프라인 및 Tinybird 데이터소스 스키마 변경
  - 별도 종목 상세 페이지(`/stock/{code}`), `섹터` 메뉴, `/stock/rs` 요약 카드, `/stock/filter` 스크리너 구현
  - 랭킹 페이지 내 텍스트 검색창 또는 복합 조건 필터

## Decisions

### 1. Tinybird 신규 파이프 `market_ranking_stocks` 설계
- **선택**: 기존 `all_rs_stocks`를 수정하지 않고 전용 파이프 `tinybird/pipes/market_ranking_stocks.py`를 신설합니다.
- **이유**:
  - `all_rs_stocks`는 `volume` 컬럼을 포함하지 않으며 `ANY INNER JOIN`으로 RS가 없는 신규 상장 대형주/거래대금 상위주를 제외하고 최대 5,000행을 반환합니다.
  - `market_ranking_stocks`는 `target_date`, `metric`(`rs` | `amount` | `gainers` | `losers` | `volume` | `marcap`), `market_name`(`ALL` | `KOSPI` | `KOSDAQ`), `limit`(기본 `50`) 파라미터를 받아 서버 측에서 정확히 50행만 반환하므로 네트워크 페이로드와 렌더링 비용이 매우 작습니다.
- **SQL 조인 및 엣지 케이스 처리**:
  - `filtered_stocks`: `krx_daily_stocks`에서 `date = {{Date(target_date)}}`, 스팩(`.*스팩.*`) 및 비보통주 코드(`.*[579KLMNO]$`) 제외. `market_name`이 `KOSPI` 또는 `KOSDAQ`이면 `AND market = {{String(market_name)}}` 조건 적용.
  - `filtered_adjusted`: `krx_daily_adjusted_stocks`에서 `date = {{Date(target_date)}}`의 `code, rs, rs_1m, rs_3m, rs_6m, rs_12m, prev_high_52w, prev_high_all_time` 조회.
  - `ranked_stocks`: `filtered_stocks s ANY LEFT JOIN filtered_adjusted i ON s.code = i.code` 후 Tinybird 템플릿 분기(`{% if metric == ... %}`)로 기준별 필터·정렬 적용:
    - `rs`: `WHERE i.rs > 0 ORDER BY i.rs DESC, i.rs_1m DESC, i.rs_3m DESC, i.rs_6m DESC, i.rs_12m DESC, s.marcap DESC`
    - `amount`: `WHERE s.amount > 0 ORDER BY s.amount DESC, s.marcap DESC`
    - `gainers`: `WHERE s.volume > 0 AND s.changes_ratio > 0 ORDER BY s.changes_ratio DESC, s.amount DESC`
    - `losers`: `WHERE s.volume > 0 AND s.changes_ratio < 0 ORDER BY s.changes_ratio ASC, s.amount DESC`
    - `volume`: `WHERE s.volume > 0 ORDER BY s.volume DESC, s.amount DESC`
    - `marcap`: `WHERE s.marcap > 0 ORDER BY s.marcap DESC`
  - `LIMIT {{Int32(limit, 50)}}`

### 2. HTMX 부분 갱신 및 상태 동기화 전략
- **선택**: 기준 탭·시장 탭·기준일 변경 모두 `GET /partials/markets/ranking`을 HTMX로 호출하여 50행 테이블 컨테이너(`#market-ranking-container`)만 교체합니다.
- **이유**:
  - 6개 기준 × 3개 시장 조합을 초기에 모두 HTML로 렌더링하면 900행이 DOM에 쌓이지만, HTMX 부분 갱신은 항상 50행만 유지하며 `(date, tab, market)` 단위로 Vercel/Cloudflare 엣지 캐싱이 자연스럽게 동작합니다.
- **상태 유지 구현**:
  - `pages/market/ranking.html` 내부 Alpine.js 상태(`tab`, `market`)가 숨김 입력(`#ranking-state-inputs`: `<input type="hidden" name="tab">`, `<input type="hidden" name="market">`)과 연동됩니다.
  - `_domain_subnav.html`에 선택적 `date_hx_include` 변수를 추가하여, 기준일 선택기 변경 시 `hx-include="#ranking-state-inputs"`로 현재 `tab`·`market`이 자동 포함되도록 합니다.
  - 탭 클릭 시 `history.replaceState`로 브라우저 URL 쿼리(`?tab=...&market=...&date=...`)를 동기화하여 새로고침·링크 공유 시 동일한 뷰가 복원됩니다.

### 3. 라우트 및 템플릿 구조
- **라우트 (`app/routes/views/market.py`)**:
  - `GET /market/ranking` (`def`, 동기 `get_latest_rs_date()` 호출): 페이지 셸 `pages/market/ranking.html` 렌더링 (`PAGE_CACHE_HEADERS`).
  - `GET /partials/markets/ranking` (`def`, 동기 Tinybird 쿼리): `get_market_ranking_data(date_str=date, tab=tab, market=market)` 호출 후 `partials/market/ranking_table.html` 렌더링 (`select_partial_cache_headers`).
- **CRUD (`app/crud/market.py`)**:
  - `VALID_RANKING_TABS`, `VALID_RANKING_MARKETS` 상수 및 화이트리스트 정규화 함수 제공.
  - 거래량 포맷터(`format_volume`: `1,000만` / `125.4만` / `85,200` 형태) 추가, 시가총액·거래대금은 기존 `format_market_cap` 재사용.
  - 각 종목에 `compute_breakout_metrics(...)`와 `build_drawer_payload(...)`를 적용하여 기존 `stock_drawer.html`과 100% 호환되는 페이로드 생성.
- **템플릿**:
  - `app/templates/partials/market/_subnav.html`: `시장 현황`(`/market`) · `랭킹`(`/market/ranking`) 공통 소메뉴. `pages/market.html`과 `pages/market/ranking.html` 모두 이를 포함.
  - `app/templates/base.html`: 데스크톱 Navbar `시장` 항목을 드롭다운으로 업그레이드. 모바일 Dock은 기존 2개(`시장`, `종목`) 유지.
  - `app/templates/pages/market/ranking.html`: `stockDrawer()` 래퍼 + `partials/market/_subnav.html` + Sticky 랭킹 컨트롤(6개 기준 칩 + 3개 시장 밑줄 탭) + `#market-ranking-container` + `partials/stock/stock_drawer.html`.
  - `app/templates/partials/market/ranking_table.html`: 순수 HTML 파셜. `[data-actual-date]` 숨김 입력 + 데스크톱 8열 / 모바일 3열 반응형 테이블.

### 4. 모바일 3열 압축 표시 규칙
- **1열 (종목)**: 순위(`1~50`, 1~3위 `text-primary font-extrabold`) + 종목명(truncate) + 하단 보조 줄(`KOSPI`/`KOSDAQ` 텍스트 + `ATH`/`52WH` 미니 배지 + 거래대금/거래량/시총 탭에서 `RS` 미니 배지)
- **2열 (핵심 지표)**:
  - `RS` · `상승` · `하락` 탭: **RS 배지** (상승/하락 탭에서도 우측에 등락률이 이미 보이므로 중앙에 RS를 배치해 추세추종 관점 강화)
  - `거래대금` 탭: **거래대금** (`1.2조`, `450억`)
  - `거래량` 탭: **거래량** (`1,250만`, `85.2만`)
  - `시가총액` 탭: **시가총액** (`500.0조`, `12.5조`)
- **3열 (가격)**: 현재가 + 등락률(`▲`/`▼`, `tabular-nums`)

## Risks / Trade-offs

- **Tinybird 파이프 배포 의존성**: 신규 파이프 `market_ranking_stocks`는 Tinybird 워크스페이스에 `tb deploy`로 배포되어야 실제 데이터가 조회됩니다. 배포 전 로컬 확인 시 빈 상태 폴백이 안전하게 표시되어야 합니다.
- **신규 상장 종목 드로어 표시**: `ANY LEFT JOIN`으로 RS가 없는 종목이 랭킹에 포함될 때 `rs = 0`으로 전달됩니다. `stock_drawer.html`과 테이블에서 `rs <= 0`일 때 `-` 또는 중립 스타일로 깨지지 않도록 확인해야 합니다.
