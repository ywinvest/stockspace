# Proposal

## Why

`시장 > 랭킹`(`/market/ranking`)과 `종목 > RS`(`/stock/rs`) 2단 대시보드 개편으로 시장 스냅샷과 RS/신고가 전용 대시보드의 역할이 명확히 분리되었습니다. 이제 추세추종 투자자가 **종목명·코드 검색과 함께 RS·RS 가속·이동평균 정배열·신고가·시가총액·거래대금 조건을 자유롭게 조합하거나, 추세추종 대가 전략 프리셋을 원클릭으로 적용해 매매 후보군을 압축할 수 있는 전용 `종목 > 스크리너`(`/stock/screener`)**가 필요합니다.

1. **추세추종 전략 프리셋 기반 1-Tap 탐색**: 모바일에서 여러 필터를 일일이 입력하는 피로도를 줄이기 위해, 검증된 4가지 추세추종 전략(`미너비니 트렌드`, `오닐 주도주 돌파`, `RS 모멘텀 가속`, `대형 주도주`)을 원클릭 프리셋으로 제공합니다.
2. **이평선 추세(`MA20/60/120/240`) + RS + 수급 복합 스크리닝**: 기존 데이터소스에 이미 적재된 `ma20`, `ma60`, `ma120`, `ma240`을 활용해 Stage 2 정배열(`close > ma60 > ma120 > ma240`) 등 추세추종 핵심 조건을 서버 측(ClickHouse/Tinybird)에서 고속 필터링합니다.
3. **모바일 심플 UX + 대용량 결과 쾌적 렌더링**: 모바일에서는 `검색창 + 프리셋 칩 + 상세 필터(N) 토글 패널`로 화면을 간결하게 유지하고, 결과 테이블은 `<template>` 기반 50건 단위 무한 스크롤 + 이벤트 위임으로 빠르게 렌더링합니다.

## What Changes

- **`종목` 도메인 소메뉴 및 데스크톱 드롭다운 확장**:
  - `partials/stock/_subnav.html` 및 `base.html` `종목` 드롭다운에 `스크리너`(`/stock/screener`)를 추가하여 `RS` | `신고가` | `스크리너` 3탭 구조를 완성합니다.
- **`종목 > 스크리너` 페이지(`/stock/screener`) 및 HTMX 파셜(`/partials/stocks/screener`) 신설**:
  - **4개 원클릭 추세추종 전략 프리셋**:
    1. `미너비니 트렌드`: `RS 80+` · `종가 > MA60 > MA120 > MA240`
    2. `오닐 주도주 돌파`: `RS 80+` · `52주 신고가` · `거래대금 100억+`
    3. `RS 모멘텀 가속`: `RS 80+` · `RS 가속 (1M > 3M > 6M)` · `종가 > MA20`
    4. `대형 주도주`: `시가총액 1조+` · `RS 80+` · `종가 > MA60`
  - **초기 기본 상태**: `시가총액 2천억 이상`(`marcap=over2000`), `전체` 시장, `RS` 내림차순으로 넓게 시작하여 이전 RS 페이지의 탐색 경험을 자연스럽게 계승합니다.
  - **커스텀 상세 필터**: 종목명·코드 검색(`q`), 시장(`전체`/`코스피`/`코스닥`), `RS` 최소값(`전체`/`70+`/`80+`/`90+`), `RS 가속` 토글, `이평선 추세`(`전체`/`장기정배열(60>120>240)`/`정배열(20>60>120)`/`20일선 위`/`60일선 위`/`240일선 위`), `신고가`(`전체`/`52주 신고가`/`역사적 신고가`), `시가총액`(`전체`/`2천억+`/`1조+`/`~2천억`), `거래대금`(`전체`/`50억+`/`100억+`/`500억+`), `필터 초기화`.
  - **반응형 필터 UX**: 모바일(`<768px`)은 `검색창 + 가로 스크롤 프리셋 칩 + 상세 필터(N) 토글 패널`, 데스크톱(`md` 이상)은 인라인 필터 바 + 시장 밑줄 탭으로 구성합니다.
  - **결과 테이블 & 무한 스크롤**: `<template>` 기반 50건 단위 무한 스크롤 + `window.TableSort` 클릭 정렬 + 모바일 3열 압축 뷰 + 행 클릭 시 기존 `Stock Drawer` 즉시 오픈.
  - **기준일 및 URL 상태 동기화**: 상단 `_domain_subnav.html` 기준일 변경 시 `date_hx_include="#screener-filter-form"`으로 현재 필터 조건을 유지하며, 필터 변경 시 브라우저 URL 쿼리 스트링을 동기화합니다.
- **Tinybird 신규 분석 파이프(`screen_stocks`) 추가**:
  - 기존 데이터소스 스키마 변경 없이 ClickHouse 측에서 복합 조건(`q`, `market_name`, `min_rs`, `rs_accel`, `ma_trend`, `new_high`, `marcap_bucket`, `min_amount_eok`, `limit`)을 필터링하여 반환합니다.
- **Non-Goals (범위 외)**:
  - 일일 KRX 수집 스크립트(`scripts/`) 및 Tinybird 데이터소스 스키마 변경은 수행하지 않습니다.
  - 사용자별 커스텀 프리셋 DB 저장(로그인/계정 기능), 재무 지표(PER/EPS) 필터, 차트 오버레이는 본 변경에 포함하지 않습니다.

## Capabilities

### New Capabilities
- `stock-screener`: `종목 > 스크리너`(`/stock/screener`, `/partials/stocks/screener`) 4개 추세추종 전략 프리셋, 8종 커스텀 조건 필터, `screen_stocks` Tinybird 파이프, 모바일 접이식 상세 필터 패널, 50건 단위 무한 스크롤 및 URL/기준일 상태 동기화 계약

### Modified Capabilities
- `rs-dashboard`: `종목` 도메인 소메뉴(`partials/stock/_subnav.html`) 및 데스크톱 Navbar `종목` 드롭다운에 `스크리너`(`/stock/screener`) 항목 추가
- `rs-stock-drawer`: `/stock/screener` 결과 테이블 행 클릭 시 서버 재요청 없는 공통 상세 드로어(`stock_drawer.html`) 오픈 지원

## Impact

- **영향받는 시스템 레이어**:
  - **`tinybird/`**: `tinybird/pipes/screen_stocks.py` 신설, `tinybird/pipes/__init__.py` 및 `tinybird/client.py` 등록.
  - **`app/crud/` & `app/routes/`**: `app/crud/stock/screener.py`, `app/routes/views/stock/screener.py` 신설 및 `app/routes/views/stock/__init__.py` 등록.
  - **`app/templates/`**: `base.html`, `partials/stock/_subnav.html`, `pages/stock/screener.html`(신설), `partials/stock/screener_table.html`(신설).
  - **`scripts/` & `app/models.py`**: 변경 없음.
