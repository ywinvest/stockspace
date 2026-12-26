# Design

## Context

`stockspace`는 FastAPI + Jinja2 + HTMX + Alpine.js + Tailwind CSS v4(브라우저 CDN) + DaisyUI v5 기반의 SSR 하이퍼미디어 아키텍처와 Tinybird(ClickHouse) 분석 엔진을 사용합니다. `krx_daily_adjusted_stocks`와 `krx_daily_stocks` 데이터소스에는 `prev_high_52w`, `prev_high_all_time`, `rs` 계열 지표, `amount`, `marcap` 등 신고가 분석에 필요한 원천 필드가 이미 적재되어 있으며, `app/routes/views/stock/`, `app/crud/stock/`, `app/templates/pages/stock/`, `app/templates/partials/stock/` 패키지가 도메인 하위 소메뉴 확장을 지원하도록 구조화되어 있습니다.

## Goals / Non-Goals

**Goals:**
- 기존 Tinybird 데이터소스 스키마 및 일일 수집 파이프라인(`scripts/`) 변경 없이 경량 Tinybird 파이프 2종(`new_high_stocks`, `new_high_breadth_history`)과 `latest_market_indices` 확장만으로 신고가 대시보드와 시장 과거일 조회를 서브초 단위로 제공합니다.
- `시장`과 `종목` 도메인 전반에 완전 불투명 고정 서브 헤더(`_domain_subnav.html`)를 도입해 가로 스크롤 소메뉴 탭과 우측 고정 기준일 선택기를 통일합니다.
- `1단(대형 KPI 필터 타일 + 20거래일 평균선 포함 SVG 추이 차트 + 3종 구간별 가로 분포 막대)` → `2단(아이콘 전용 카드/테이블 전환 종목 리스트)`의 2단 구조를 SSR + HTMX 파셜 + Alpine.js 로컬 상태 경계 안에서 구현합니다.
- 돌파 판정·드로어 페이로드·캐시 헤더·상세 드로어 컴포넌트를 공통화하여 `/market`, `/stock/rs`, `/stock/new-highs` 간 중복 코드를 제거합니다.

**Non-Goals:**
- 별도 JS 차트 라이브러리(Chart.js, Lightweight Charts 등) 도입이나 프론트엔드 빌드 파이프라인 추가는 하지 않습니다.
- 국내 증시 백테스트 미검증 지표(`DCR`, `RVOL`, `Stage 2`, `MA20 이격`, `첫 돌파`, `A+ 셋업`) 및 드로어 캔들스틱 차트는 포함하지 않습니다.

## Decisions

1. **경량 Tinybird 파이프 2종 신설 및 시장 지수 파이프 확장**
   - **결정**:
     - **`new_high_stocks(target_date)`**: `krx_daily_stocks`와 `krx_daily_adjusted_stocks`를 `target_date` 기준으로 조인하고 스팩(`.*스팩.*`)·비보통주(`.*[579KLMNO]$`)를 제외한 뒤 `amount > 0 AND prev_high_52w > 0 AND close > prev_high_52w`인 엄격한 종가 돌파 종목만 거래대금(`amount`) 내림차순으로 반환합니다.
     - **`new_high_breadth_history(target_date, days=20)`**: `target_date` 이하 최근 `20`거래일(1개월 매매 사이클) 구간에 대해 일자별 `high_52w_count`, `ath_count`, `kospi_52w_count`, `kosdaq_52w_count`, `kospi_ath_count`, `kosdaq_ath_count`를 집계해 오름차순으로 반환합니다.
     - **`latest_market_indices(target_date=None)`**: 선택적 `target_date` 전달 시 `AND date <= {{Date(target_date)}}` 조건으로 해당 기준일 이하 최근 2거래일 지수를 조회하여 `/market?date=YYYY-MM-DD` 과거 조회를 지원합니다.
   - **근거**: 불필요한 다중일 평균 거래량 윈도우 스캔 없이 단일 거래일 돌파 종목과 20거래일 브레드스만 스캔하므로 ClickHouse 쿼리 비용과 응답 페이로드가 최소화됩니다.

2. **20거래일 브레드스 차트: 서버 렌더링 네이티브 SVG + Alpine 반응형 바인딩**
   - **결정**:
     - `<svg>` 내부에서 `<template x-for>`를 사용하면 브라우저가 SVG 네임스페이스 밖의 `HTMLUnknownElement`를 생성하므로, Jinja2 `{% for day in breadth_history %}`로 20개의 `<g>`/`<rect>` 요소를 서버에서 직접 생성하고 `:x`, `:y`, `:width`, `:height`, `x-show`를 Alpine `chartBars[i]`에 바인딩합니다.
     - Tailwind v4 브라우저 런타임에서 `fill-info` 등이 검정색(`rgb(0, 0, 0)`)으로 폴백되는 문제를 방지하기 위해 모든 SVG 도형은 `fill="currentColor"` / `stroke="currentColor"`와 `text-amber-500` · `text-rose-500` · `text-base-content` 클래스를 조합합니다.
     - 차트 내부에는 현재 활성 시리즈의 20거래일 평균을 나타내는 동적 가로 점선(`<line stroke-dasharray="3 3">`)과 우측 상단 `평균 N` 캡션을 표시하고, 날짜 라벨(`start · mid · end`)은 `preserveAspectRatio="none"` 왜곡을 피하기 위해 SVG 하단 외부 HTML `flex justify-between font-mono` 행으로 분리합니다.
   - **근거**: Light/Dark 테마 모두에서 선명한 대비를 보장하면서도 KPI 타일(`52주`/`역사적`) 및 시장 필터(`KOSPI`/`KOSDAQ`) 클릭 시 0ms로 막대 높이와 20일 평균선이 재계산됩니다.

3. **시각적 색상 위계 분리 및 3종 구간별 가로 분포 막대 매크로**
   - **결정**:
     - 한 카드 안에서 필터 역할이 겹치지 않도록 돌파 유형 KPI는 `Amber`(`52주 신고가`) / `Rose`(`역사적 신고가`), 시장은 RS 랭킹 배지와 통일된 DaisyUI 시맨틱 `info`(`KOSPI`) / `secondary`(`KOSDAQ`), 거래대금은 `Emerald` 3단계(`~100억` · `~500억` · `500억+`), 시가총액은 `Indigo` 3단계(`~2천억` · `~1조` · `1조+`)로 팔레트를 분리합니다.
     - 3종의 가로 분포 막대 마크업은 `new_highs_content.html` 내 Jinja2 `distribution_bar` 매크로와 `new_highs.html`의 `calcBucketDist(items, getKey, keys)` 헬퍼로 단일화합니다.
   - **근거**: 별도 드롭다운 없이 각 구간의 종목 비중을 시각적으로 확인하면서 동시에 클릭 한 번으로 토글 필터링할 수 있습니다.

4. **완전 불투명 고정 도메인 서브 헤더 (`_domain_subnav.html`) 및 Sticky 오프셋 동기화**
   - **결정**:
     - `_domain_subnav.html`을 `sticky top-16 z-40 bg-base-200 border-b border-base-300`(반투명 블러 제거)으로 고정하고, `ResizeObserver`로 `--domain-subnav-height` CSS 변수를 갱신합니다.
     - `rs.html`의 `#sticky-header-block`은 `top: calc(64px + var(--domain-subnav-height, 62px))`를 사용해 서브 헤더 아래에 정확히 고정됩니다.
     - 각 HTMX 파셜(`market_status.html`, `rs_table.html`, `new_highs_content.html`)은 `<input type="hidden" data-actual-date value="{{ actual_date }}">` 계약을 통해 서브 헤더의 날짜 입력기 값과 소메뉴 탭 링크의 `?date=` 쿼리를 자동 동기화합니다.
   - **근거**: 스크롤 시 뒤쪽 콘텐츠가 비치지 않아 가독성이 높고, 도메인 간 이동 시 선택한 기준일이 자연스럽게 유지됩니다.

5. **아이콘 전용 카드/테이블 보기 전환 및 RS 테이블 스타일 통일**
   - **결정**:
     - 2단 우측 상단에 텍스트 없는 아이콘 전용 토글 버튼(`card` / `table`, `localStorage` 키 `newHighsViewMode` 저장, 기본값 `card`)을 배치합니다.
     - 카드 뷰는 정보량이 충분하므로 한글 배지(`역사적신고가` / `52주신고가`)를 사용하고, 고밀도 테이블 뷰는 `/stock/rs` 테이블과 완전히 동일한 스타일(`ATH` / `52WH` 배지, `▲`/`▼` 등락률, RS 점수 구간별 아웃라인 배지, `KOSPI`/`KOSDAQ` 배지, 데스크톱 9개 정렬 가능 컬럼, 모바일 `<768px` `종목명`·`등락률(%)`·`RS` 3컬럼)을 사용합니다.
   - **근거**: 종목 수가 적은 장세에서는 카드로 핵심 지표를 직관적으로 훑어보고, 신고가 종목이 급증하는 강세장에서는 RS 랭킹과 동일한 고밀도 정렬 테이블로 빠르게 비교할 수 있습니다.

6. **공통 상세 드로어(`stock_drawer.html`) 및 백엔드 CRUD/캐시 모듈 통합**
   - **결정**:
     - `stock_drawer.html` 내부에 1회성 `Alpine.data('stockDrawer', ...)` 등록 스크립트를 함께 배치하고 구 `rs_drawer.html` 래퍼를 제거합니다.
     - `app/crud/stock/__init__.py`에 `get_latest_rs_date()`, `compute_breakout_metrics()`, `build_drawer_payload()`를 집중화하고, `app/routes/views/_cache.py`에 `PAGE_CACHE_HEADERS`와 `select_partial_cache_headers()`를 추출해 `/market`, `/stock/rs`, `/stock/new-highs`가 공유합니다.
   - **근거**: Locality of Behavior(LoB)와 Thin Routers / Fat CRUD 원칙을 유지하면서 세 화면의 돌파 판정 공식, 드로어 스키마, 캐싱 정책이 어긋날 위험을 원천 차단합니다.

## Risks / Trade-offs

- **[HTML 속성 내 종목명 특수문자 이스케이프]** → `@click="$dispatch('open-stock-drawer', ...)"` 내부에 JSON 페이로드를 직렬화할 때 큰따옴표 충돌이 발생하지 않도록 서버에서 사전 생성한 `drawer_payload`에 반드시 `|tojson|forceescape` 필터를 적용합니다.
- **[Sticky 다단 고정 시 모바일 세로 공간]** → 서브 헤더 높이를 컴팩트하게 유지하고 모바일 테이블에서는 핵심 3컬럼만 노출하여 작은 화면에서도 데이터 가시 영역을 확보합니다.
- **[거래정지·기준 최고가 누락 경계 케이스]** → `amount <= 0` 또는 `prev_high_* <= 0`, `close == prev_high_*`인 경우 돌파 판정에서 엄격히 제외하도록 파이프 SQL과 `compute_breakout_metrics()` 양쪽에서 방어하고 단위 테스트로 검증합니다.
