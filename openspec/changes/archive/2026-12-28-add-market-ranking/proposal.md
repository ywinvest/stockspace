# Proposal

## Why

현재 `stockspace`의 `시장` 도메인(`/market`)은 KOSPI/KOSDAQ 추세 신호등과 각 시장의 RS Top 5만 제공하는 단일 탭(`시장 현황`)으로 구성되어 있습니다. 추세추종 투자자가 매일 장세를 점검한 직후 **시장 전체의 상대강도(RS)·자금 흐름(거래대금·거래량)·대형주(시가총액)·급등락(상승·하락) 상위 종목을 빠르게 훑어볼 수 있는 간략 스냅샷 화면**이 부재합니다.

1. **시장 전체 펄스(Market Pulse) 스캔 진입점 부재**: 현재 거래대금·거래량·시가총액·등락률 기준 상위 종목을 보려면 `/stock/rs` 전체 테이블에서 수동 정렬하거나 외부 증권사 앱을 병행해야 합니다.
2. **`시장 → 섹터(예정) → 종목` Top-Down 정보구조 정립**: 모바일 하단 Dock을 `시장` · `종목`(향후 가운데 `섹터` 추가)으로 유지하면서, 시장 전체 스냅샷 성격의 `랭킹`을 `시장` 소메뉴로 배치하면 도메인별 서브탭 균형(`시장`: 2탭, `종목`: 향후 3탭)과 하향식 의사결정 흐름이 선명해집니다.
3. **추세추종 정체성이 녹아 있는 모바일 친화적 간략 랭킹**: 일반 증권사 랭킹과 달리 `RS`를 기본 탭으로 두고, 거래대금·상승·하락·거래량·시가총액 탭에서도 각 종목의 `RS` 및 신고가(`ATH`/`52WH`) 배지를 함께 노출하여 유동성과 모멘텀이 겹치는 주도주를 1초 만에 포착할 수 있도록 합니다.

## What Changes

- **`시장` 도메인 공통 서브 네비게이션(`partials/market/_subnav.html`) 및 데스크톱 드롭다운 확장**:
  - `시장` 소메뉴에 `시장 현황`(`/market`)과 `랭킹`(`/market/ranking`) 2개 탭을 제공합니다.
  - 데스크톱 Navbar(`base.html`)의 `시장` 메뉴를 `종목`과 동일한 호버 드롭다운(`시장 현황`, `랭킹`)으로 확장합니다.
  - 모바일 하단 Dock은 기존 2개(`시장`, `종목`)와 좌우 스와이프 내비게이션을 그대로 유지합니다.
- **`시장 > 랭킹` 페이지(`/market/ranking`) 및 HTMX 파셜(`/partials/markets/ranking`) 신설**:
  - **6개 정렬 기준 탭**: `RS`(기본 탭), `거래대금`, `상승`, `하락`, `거래량`, `시가총액`.
  - **시장 구분 탭**: `전체`(`ALL`), `코스피`(`KOSPI`), `코스닥`(`KOSDAQ`).
  - **Top 50 간략 스냅샷**: 기준 탭 × 시장 구분별 상위 50개 보통주(스팩·비보통주 제외)만 조회하여 빠른 로딩과 모바일 스크롤 쾌적성을 확보합니다.
  - **기준일(`?date=YYYY-MM-DD`) 연동**: 상단 `_domain_subnav.html` 기준일 선택기 변경 시 현재 선택된 `tab` 및 `market` 상태를 유지한 채 과거 거래일 랭킹을 조회합니다.
  - **모바일 3열 초간략 레이아웃**: 모바일(`<768px`)에서는 `[순위·종목명(+시장/RS/신고가 미니 배지)] · [선택 기준 핵심 지표] · [현재가/등락률]` 3열로 압축 표시합니다.
- **Tinybird 신규 분석 파이프(`market_ranking_stocks`) 추가**:
  - 기존 데이터소스(`krx_daily_stocks`, `krx_daily_adjusted_stocks`) 스키마 변경 없이 `target_date`, `metric`, `market_name`, `limit` 파라미터로 6개 기준 Top N 종목(`volume` 포함)을 반환하는 엔드포인트 파이프를 추가합니다.
- **공통 종목 상세 드로어(`stock_drawer.html`) 재사용**:
  - `/market/ranking` 행 클릭 시 별도 HTTP 요청 없이 기존 `Stock Drawer`(데스크톱 우측 슬라이드오버 / 모바일 하단 바텀시트)가 즉시 열리도록 연동합니다.
- **Non-Goals (범위 외)**:
  - 일일 KRX 수집 스크립트(`scripts/`) 및 Tinybird 기존 데이터소스 스키마 변경은 수행하지 않습니다.
  - 별도 종목 상세 페이지(`/stock/{code}`), 섹터 메뉴(`/sector`), 기존 `/stock/rs` 상단 요약 카드 추가 및 `/stock/filter` 스크리너 신설은 후속 변경으로 분리합니다.
  - 랭킹 화면 내 다중 조건 복합 필터(시총 구간 + RS 구간 동시 필터 등)나 검색창은 넣지 않습니다(간략 스냅샷 목적 유지).

## Capabilities

### New Capabilities
- `market-ranking`: `시장 > 랭킹`(`/market/ranking`, `/partials/markets/ranking`) 6개 기준(`RS` 기본, `거래대금`, `상승`, `하락`, `거래량`, `시가총액`) × 시장 구분(`전체`/`KOSPI`/`KOSDAQ`) Top 50 간략 랭킹, `market_ranking_stocks` Tinybird 파이프, 모바일 3열 압축 뷰 및 기준일 상태 유지 계약

### Modified Capabilities
- `market-dashboard`: `시장` 도메인 공통 서브 헤더(`partials/market/_subnav.html`)에 `랭킹` 탭 추가 및 데스크톱 Navbar `시장` 드롭다운 확장
- `rs-stock-drawer`: `/market/ranking` 랭킹 테이블 행 클릭 시 서버 재요청 없는 공통 상세 드로어(`stock_drawer.html`) 오픈 지원

## Impact

- **영향받는 시스템 레이어**:
  - **`tinybird/`**: `tinybird/pipes/market_ranking_stocks.py` 신설, `tinybird/pipes/__init__.py` 및 `tinybird/client.py` 등록.
  - **`app/crud/` & `app/routes/`**: `app/crud/market.py`에 랭킹 조회·포맷팅 함수 추가(또는 `app/crud/market_ranking.py` 분리), `app/routes/views/market.py`에 `/market/ranking` 및 `/partials/markets/ranking` 라우트 추가.
  - **`app/templates/`**: `base.html`, `partials/market/_subnav.html`(신설), `pages/market.html`, `pages/market/ranking.html`(신설), `partials/market/ranking_table.html`(신설).
  - **`scripts/` & `app/models.py`**: 변경 없음.
