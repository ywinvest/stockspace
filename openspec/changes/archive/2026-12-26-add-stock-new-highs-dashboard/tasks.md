# Tasks

## 1. Tinybird 분석 파이프 구현 및 Cloud 배포

- [x] 1.1 `tinybird/pipes/new_high_stocks.py`를 작성하여 `target_date` 기준 스팩(`.*스팩.*`)·비보통주(`.*[579KLMNO]$`) 제외 및 `amount > 0 AND prev_high_52w > 0 AND close > prev_high_52w` 엄격 돌파 종목을 거래대금 내림차순으로 반환하도록 정의한다.
- [x] 1.2 `tinybird/pipes/new_high_breadth_history.py`를 작성하여 `target_date` 기준 최근 `days`(기본 `20`) 거래일 일자별 `high_52w_count`, `ath_count`, `kospi_52w_count`, `kosdaq_52w_count`, `kospi_ath_count`, `kosdaq_ath_count` 시계열을 오름차순으로 반환하도록 정의한다.
- [x] 1.3 `tinybird/pipes/latest_market_indices.py`에 선택적 `target_date` 파라미터(`AND date <= {{Date(target_date)}}`)를 추가하고, `tinybird/pipes/__init__.py` 및 `tinybird/client.py`에 신규 파이프를 등록한 뒤 Tinybird Cloud에 배포·검증한다.

## 2. Backend CRUD, 캐시 헬퍼 및 FastAPI View 라우트 구현

- [x] 2.1 `app/crud/stock/__init__.py`에 공통 최신 기준일 조회(`get_latest_rs_date`), 돌파 판정·돌파율 계산(`compute_breakout_metrics`), 공통 드로어 페이로드 생성(`build_drawer_payload`)을 집중화하고 `app/crud/stock/rs.py`와 `app/crud/market.py`(선택적 `target_date` 지원 포함)가 이를 재사용하도록 리팩토링한다.
- [x] 2.2 `app/crud/stock/new_highs.py`를 작성하여 `new_high_stocks` 및 `new_high_breadth_history(days=20)` 조회, 엄격 돌파 지표·억 단위 환산·드로어 페이로드 가공(`enrich_new_high_row`), 1단 브레드스 KPI 요약(`summarize_breadth_kpis`)을 구현한다.
- [x] 2.3 `app/routes/views/_cache.py`에 공통 `PAGE_CACHE_HEADERS` 및 `select_partial_cache_headers(date, has_data=...)`를 추출하고, `/market`, `/stock/rs`, `/stock/new-highs` 및 각 `/partials/*` 엔드포인트를 표준 `def`(블로킹 I/O) / `async def`(리다이렉트) 규칙에 맞춰 구현·등록한다.

## 3. 공통 도메인 서브 헤더 및 상세 드로어 통합

- [x] 3.1 `app/templates/base.html` 데스크톱 Navbar의 `종목` 항목에 `RS 랭킹`(`/stock/rs`)과 `신고가`(`/stock/new-highs`) 드롭다운을 추가하고 모바일 하단 `dock` 및 좌우 스와이프 동작을 유지한다.
- [x] 3.2 완전 불투명(`bg-base-200 border-b border-base-300`) 고정 도메인 서브 헤더 `app/templates/partials/_domain_subnav.html`(좌측 가로 스크롤 소메뉴 탭 + 우측 RS 스타일 기준일 선택기, `--domain-subnav-height` 및 `input[data-actual-date]` 동기화)을 작성하여 `/market`, `/stock/rs`, `/stock/new-highs`에 공통 적용하고 `rs.html` 툴바 내 중복 날짜 입력기를 제거한다.
- [x] 3.3 `app/templates/partials/stock/stock_drawer.html` 내부에 1회성 `Alpine.data('stockDrawer', ...)` 등록을 내장하고 구 `rs_drawer.html` 래퍼 및 각 페이지의 중복 드로어 JS를 제거한다.

## 4. 신고가 전용 대시보드 템플릿 구현 및 중복 제거

- [x] 4.1 `app/templates/pages/stock/new_highs.html`에 공통 서브 헤더, 공통 `stock_drawer.html`, 초기 HTMX 로딩(`hx-get="/partials/stocks/new-highs"`), 그리고 `calcBucketDist` 기반 분포 계산·필터·정렬·뷰 모드(`card`/`table`, `localStorage` 유지) Alpine 상태(`newHighsDashboard`)를 구현한다.
- [x] 4.2 `app/templates/partials/stock/new_highs_content.html`에 1단(클릭 가능한 대형 `52주 신고가`/`역사적 신고가` KPI 타일 + `fill="currentColor"` 기반 `최근 20거래일 추이` SVG 막대 차트·20일 평균 가로 점선·외부 3지점 날짜 라벨 + `distribution_bar` 매크로 기반 `시장`·`거래대금`·`시가총액` 가로 분포 막대)과 2단(아이콘 전용 카드/테이블 보기 전환 토글, 한글 배지 카드 그리드 및 RS 스타일 통일 `ATH`/`52WH` 반응형 정렬 테이블)을 구현한다.

## 5. 단위 테스트 및 브라우저 통합 검증 (Verification)

- [x] 5.1 경계 케이스(`amount == 0`, `close == prev_high_*`, 기준 최고가 누락), 공통 헬퍼(`compute_breakout_metrics`, `build_drawer_payload`, `select_partial_cache_headers`), 그리고 `/market`·`/stock/rs`·`/stock/new-highs` 라우트/파셜 캐싱에 대한 `pytest` 테스트 스위트를 실행해 100% 통과를 확인한다.
- [x] 5.2 로컬 FastAPI 서버와 Playwright를 이용해 데스크톱(`1280x900`) 및 모바일(`390x844`) 뷰포트, Light/Dark 테마에서 서브 헤더 날짜 동기화, 20일 추이 SVG 막대/평균선 렌더링(Dark 모드 비검정색 확인), KPI·가로 분포 막대 필터링, 아이콘 전용 카드/테이블 전환 및 컬럼 정렬, `/stock/rs`와 `/stock/new-highs`(카드·테이블) 상세 드로어 오픈/닫기, 콘솔 에러 0건을 검증한다.

## Workflow follow-up

- 사용자 UI 최종 확인 및 승인 후 `add-stock-new-highs-dashboard` 변경을 `openspec/specs/`로 동기화하고 `openspec/changes/archive/`로 아카이브한다.
