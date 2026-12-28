# Design: `종목 > 스크리너` (`add-stock-screener`)

## Context

`종목 > RS`(`/stock/rs`)와 `종목 > 신고가`(`/stock/new-highs`)가 각각 `RS 80+`와 `신고가`에 특화된 2단 대시보드로 정립되면서, 전체 보통주 유니버스에서 **종목명/코드 검색, 이동평균 추세(`MA20/60/120/240`), RS, 신고가, 시가총액, 거래대금**을 자유롭게 조합하거나 추세추종 전략 프리셋을 1-Tap으로 실행할 전용 `종목 > 스크리너`(`/stock/screener`)를 신설합니다.

## Goals / Non-Goals

- **Goals**:
  - `screen_stocks` Tinybird 파이프로 ClickHouse 측 고속 복합 필터링 수행 (불필요한 전 종목 HTML 전송 방지)
  - 4개 추세추종 전략 프리셋(`미너비니 트렌드`, `오닐 주도주 돌파`, `RS 모멘텀 가속`, `대형 주도주`) 1-Tap 실행
  - 초기 진입 시 `시가총액 2천억+` 기본 적용으로 넓은 탐색 시작점 제공
  - 모바일(`검색창 + 프리셋 칩 + 상세 필터(N) 토글 패널`)과 데스크톱(인라인 필터 바)에 최적화된 반응형 UI
  - `<template>` 기반 50건 단위 무한 스크롤 + `window.TableSort` 정렬 + 기존 `Stock Drawer` 재사용
- **Non-Goals**:
  - `scripts/` 수집 로직 및 Tinybird 데이터소스 스키마 변경
  - 사용자 계정별 프리셋 저장, 재무(PER/EPS) 필터, 개별 차트 뷰

## Decisions

### 1. Server-Side Tinybird 파이프 `screen_stocks` 설계
- **선택**: 전 종목(2,400+개)을 매번 브라우저로 보내지 않고, `tinybird/pipes/screen_stocks.py`에서 ClickHouse 조건 필터링을 수행해 매칭 종목(최대 `limit=1000`)만 반환합니다.
- **이유**:
  - `krx_daily_adjusted_stocks`의 `ma20`, `ma60`, `ma120`, `ma240`까지 포함해 2,400종목을 HTML로 직렬화하면 페이로드가 비대해집니다.
  - 서버 측 필터링은 프리셋 클릭 시 보통 10~150개 종목만 반환하므로 응답 크기가 수십 KB 수준으로 매우 빠르고, 쿼리 조합별로 Vercel/Cloudflare 엣지 캐싱도 자연스럽게 동작합니다.
- **SQL 조건 설계**:
  - `filtered_stocks`: `krx_daily_stocks`에서 `date = {{Date(target_date)}}`, `amount > 0`, 스팩·비보통주 제외, 선택적 `market_name`, `marcap_bucket`, `min_amount_eok`, `q` 필터 적용.
  - `filtered_adjusted`: `krx_daily_adjusted_stocks`에서 `date = {{Date(target_date)}}`의 `rs`, `rs_1m~12m`, `ma20`, `ma60`, `ma120`, `ma240`, `prev_high_52w`, `prev_high_all_time` 조회.
  - `screened`: `ANY LEFT JOIN` 후 `min_rs`, `rs_accel`, `ma_trend`, `new_high` 조건을 Tinybird `{% if ... %}` 분기로 적용하고 `ORDER BY i.rs DESC, i.rs_1m DESC, i.rs_3m DESC, i.rs_6m DESC, i.rs_12m DESC, s.marcap DESC LIMIT {{Int32(limit, 1000)}}`.

### 2. 프리셋 및 커스텀 필터 상태 관리 (Alpine.js + HTMX)
- `pages/stock/screener.html`의 `stockScreener(initialState)` Alpine 컴포넌트가 모든 필터 값(`q`, `market`, `min_rs`, `rs_accel`, `ma_trend`, `new_high`, `marcap`, `min_amount`, `preset`)과 모바일 패널 열림 상태(`mobileFiltersOpen`)를 관리합니다.
- 모든 필터 값은 숨김/바인딩 `<form id="screener-filter-form">` 입력과 동기화되어, 상단 `_domain_subnav.html`의 기준일 선택기가 `date_hx_include="#screener-filter-form"`으로 현재 조건을 자동 포함합니다.
- 검색어(`q`) 입력은 `300ms` 디바운스 후 `fetchResults()`를 호출하고, 프리셋·드롭다운·토글 변경은 즉시 `window.htmx.ajax('GET', '/partials/stocks/screener?...', { source: '#screener-results-container', target: '#screener-results-container' })`와 `history.replaceState`를 수행합니다.

### 3. 결과 테이블 & 50건 단위 무한 스크롤
- `partials/stock/screener_table.html`은 `/stock/rs`에서 검증된 동일 패턴을 사용합니다:
  - 단일 `<script id="screener-drawer-payloads" type="application/json">`
  - `<template id="screener-rows-template">` + `IntersectionObserver` 50건 단위 배치 렌더링
  - `<tbody>` 단일 클릭 이벤트 위임 → `open-stock-drawer` 발송
  - 데스크톱 컬럼(`순위`, `종목명`+`가속`/`정배열`/`ATH`/`52WH` 배지, `현재가`, `등락률(%)`, `RS`, `1M`, `3M`, `시장`, `시가총액`, `거래대금`) 클릭 시 `window.TableSort.sortRowsByDataset`으로 전체 매칭 결과 재정렬 후 상위 50건 렌더링
  - 모바일(`<768px`) 3열 압축 뷰 (`종목명`+배지, `현재가·등락률`, `RS`)

## Risks / Trade-offs

- **프리셋과 커스텀 필터의 일관성**: `marcap=over2000`이 기본값이지만 `미너비니 트렌드` 등 프리셋을 누르면 프리셋에 정의된 조건만 깔끔하게 세팅(기존 `marcap=over2000` 해제)하여 프리셋의 순수 결과를 보여주고, 사용자가 원하면 그 위에 `시가총액` 조건을 추가로 얹을 수 있도록 설계합니다.
