# Proposal

## Why

WICS 기준 일별 종목-섹터/산업군 매핑 데이터(`krx_daily_stock_sectors`)가 Tinybird에 적재됨에 따라, 현재 준비중(`_coming_soon.html`)으로 비어 있는 **`섹터` 도메인(`/sector`)**을 실제 대시보드로 오픈할 수 있게 되었습니다.

1. **토스증권식 시각적 직관(트리맵) + 네이버증권식 정량 비교(업종 랭킹 테이블) 결합**: 시가총액·거래대금 비례 계층형 트리맵으로 시장 자금 쏠림과 등락 온도를 1초 만에 파악하고, 바로 아래 상세 랭킹 테이블에서 28개 산업군의 등락률·RS·신고가·상승비율(Breadth)·대표 주도주를 정밀 비교합니다.
2. **`stockspace`만의 추세추종 차별화**: 기존 증권사 히트맵이 '당일 등락률'만 제공하는 한계를 넘어, **크기(`시가총액` | `거래대금`) × 색상(`등락률` | `평균 RS`)** 축 전환을 제공하여 "오늘 하루 반짝 오른 업종"과 "추세적 주도 산업군"을 즉시 구분합니다.
3. **섹터 → 산업군 → 개별 종목 드릴다운 및 기존 드로어 재사용**: 트리맵 또는 테이블에서 산업군 클릭 시 소속 종목 트리맵·리스트로 드릴다운하고, 개별 종목 클릭 시 기존 `stock_drawer.html`을 그대로 열어 `시장 → 섹터 → 종목` 하향식 분석 흐름을 완성합니다.

## What Changes

- **Tinybird 신규 분석 파이프 2종 추가 및 배포**:
  - `sector_overview`: `krx_daily_stock_sectors` × `krx_daily_stocks` × `krx_daily_adjusted_stocks`를 조인해 기준일·시장(`ALL`/`KOSPI`/`KOSDAQ`)별 WICS 28개 산업군 통계(종목수, 시가총액 합계, 거래대금 합계, 시총가중/평균 등락률, 평균 RS, RS 80+ 종목수, 52주 신고가 종목수, 상승/보합/하락 종목수, 대표 주도주 Top 2)를 반환합니다.
  - `sector_stocks`: 특정 기준일·`industry_code`(또는 `sector_code`)·시장 기준 소속 종목 리스트(시세·등락률·RS 5종·52주/역사적 신고가·시총·거래대금·산업군 비중 `wgt`)를 반환합니다.
- **백엔드 CRUD 및 뷰 라우트 신설**:
  - `app/crud/sector.py`: 시장 파라미터 정규화, WICS 섹터/산업군 요약 집계, 대표 KPI 3종(주도 산업군·자금 유입 1위·신고가 최다) 산출, 트리맵 JSON 데이터 및 소속 종목 드로어 페이로드 포맷팅.
  - `app/routes/views/sector.py`: `/sector`(SSR 앱 셸), `/partials/sectors/overview`(트리맵 + 산업군 랭킹 테이블 HTMX 파셜), `/partials/sectors/stocks`(특정 산업군/섹터 소속 종목 드릴다운 HTMX 파셜).
  - `app/routes/views/coming_soon.py`에서 `/sector` 제거(전략 `/strategy`만 유지), `app/routes/views/shells.py`의 `sector` 셸에 기준일 및 시장 파라미터 연동.
- **프론트엔드 계층형 Squarified Treemap 및 반응형 대시보드 구현**:
  - `app/static/js/sector_treemap.js`: 외부 차트 라이브러리 없는 경량 Squarified Treemap 레이아웃 엔진 + Alpine.js 컨트롤러(`sectorDashboard`, `sectorStocksTreemap`).
    - 데스크톱: 10개 WICS 섹터 프레임 내 28개 산업군 중첩 트리맵(Nested Treemap).
    - 모바일(`<768px`): 10개 대분류 섹터 타일 → 탭 시 하위 산업군 줌인 → 소속 종목 드릴다운의 2단 터치 친화 구조 + `[히트맵]`/`[리스트]` 빠른 포커스 전환.
    - 크기(`시가총액` | `거래대금`) × 색상(`등락률` | `평균 RS`) 실시간 전환 및 Light/Dark 테마 전용 히트맵 컬러 스케일.
  - `app/templates/pages/sector.html`, `app/templates/partials/shells/sector.html`, `app/templates/partials/sector/overview.html`, `app/templates/partials/sector/stocks_panel.html`.
- **글로벌 내비게이션 정식 오픈 전환**:
  - `app/templates/base.html`, `app/static/js/mobile_pager.js`, `app/deps.py`: `섹터` 메뉴의 `Soon` 배지·톤다운 스타일 제거, 신규 오픈 `N` 배지(`MENU_BADGES["sector"] = "N"`) 적용, 모바일 상단 기준일 선택기 및 `?date=` 동기화 활성화.
- **Non-Goals (범위 외)**:
  - 네이버 금융 테마(N:M) 탭 및 데이터 적재는 이번 변경에서 제외합니다.
  - `stock_drawer.html` 내부 레이아웃 개편이나 과거 다중 거래일 섹터 시계열 차트(라인 차트)는 후속 변경으로 분리합니다.

## Capabilities

### New Capabilities
- `sector-dashboard`: WICS 10개 섹터 / 28개 산업군 계층형 트리맵(크기·색상 축 전환, 데스크톱 중첩·모바일 2단 드릴다운), 산업군 상세 랭킹 테이블, 소속 종목 드릴다운 및 `stock_drawer` 연동, `sector_overview`·`sector_stocks` Tinybird 파이프 계약

### Modified Capabilities
- `global-navigation`: `섹터`(`/sector`) 도메인의 `Soon` 준비중 상태 해제, `N` 신규 배지 적용 및 모바일/데스크톱 기준일 선택기·통합 빈 상태(`_no_data_date.html`) 활성화

## Impact

- **영향받는 시스템 레이어**:
  - **`tinybird/`**: `tinybird/pipes/sector_overview.py`, `tinybird/pipes/sector_stocks.py` 신설, `tinybird/pipes/__init__.py` 및 `tinybird/client.py` 등록.
  - **`app/crud/` & `app/routes/` & `app/deps.py`**: `app/crud/sector.py`, `app/routes/views/sector.py` 신설, `coming_soon.py`, `shells.py`, `views/__init__.py`, `deps.py` 수정.
  - **`app/templates/` & `app/static/js/`**: `sector_treemap.js` 신설, `base.html`, `mobile_pager.js`, `pages/sector.html`, `partials/shells/sector.html`, `partials/sector/overview.html`, `partials/sector/stocks_panel.html` 구현.
  - **`tests/`**: `tests/crud/test_sector.py`, `tests/routes/test_sector.py` 신설 및 `test_api_and_misc.py`, `test_no_data_date_state.py` 갱신.
