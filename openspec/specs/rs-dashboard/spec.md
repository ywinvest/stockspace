# rs-dashboard Specification

## Purpose

전 종목의 수정주가 기반 상대강도(RS) 순위와 돌파 상태(`ATH`/`52WH`)를 날짜별로 조회하고, 브라우저 메모리 상에서 검색·패싯 필터링·컬럼 정렬·무한 스크롤로 즉시 탐색하는 RS 대시보드 동작을 정의합니다.

## Requirements

### Requirement: RS Dashboard Routing, Lazy Loading, and Caching
시스템은 `/rs` 및 `/stock` 접근을 정규 경로 `/stock/rs`로 리다이렉트해야 하며(SHALL), 페이지 셸(`/stock/rs`)과 HTMX 테이블 파셜(`/partials/stocks/rs`)에 차등 엣지 캐싱을 적용해야 한다(MUST).

#### Scenario: Legacy route redirect preserving date query
- **WHEN** 사용자가 `/rs` 또는 `/stock`(선택적 `?date=YYYY-MM-DD` 포함)으로 접속한다
- **THEN** 시스템은 동일한 `date` 쿼리 파라미터를 유지한 채 `/stock/rs`로 HTTP 307 리다이렉트한다

#### Scenario: Asynchronous HTMX table loading and cache headers
- **WHEN** `/stock/rs` 페이지가 로드되어 `GET /partials/stocks/rs`를 호출한다
- **THEN** 페이지 셸은 최신 거래일을 `date`로 주입하고 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600`을 반환하며, 테이블 파셜은 `date`가 명시된 비어 있지 않은 응답에 `Cache-Control: public, s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에 `s-maxage=300, stale-while-revalidate=600`, 빈 응답에 `no-store` 헤더와 함께 스팩·우선주가 제외된 종목 행 목록을 반환한다

### Requirement: Trade Date Selection and Effective Date Sync
시스템은 공통 고정 도메인 서브 헤더(`_domain_subnav.html`) 우측의 날짜 선택기를 통해 `date` 파라미터 미지정 시 데이터가 존재하는 최신 거래일을 자동 조회해 동기화하고, 날짜 변경 시 부분 갱신과 URL 히스토리 및 서브 탭 링크(`?date=`) 업데이트를 수행해야 한다(SHALL).

#### Scenario: Default latest trading date synchronization in sticky domain subnav
- **WHEN** 사용자가 `date` 쿼리 없이 `/stock/rs`에 진입하여 테이블 파셜이 스왑된다
- **THEN** 고정 도메인 서브 헤더의 날짜 선택기(`input[name="date"]`) 값과 소메뉴 탭 링크가 실제 렌더링된 최신 영업일(`input[data-actual-date]`)로 자동 동기화되며, 테이블 필터 툴바 내에 중복 날짜 입력기는 노출되지 않는다

#### Scenario: User selects a specific historical date
- **WHEN** 사용자가 고정 도메인 서브 헤더의 날짜 선택기에서 특정 날짜(`YYYY-MM-DD`)를 변경한다
- **THEN** HTMX가 `/partials/stocks/rs?date=YYYY-MM-DD`로 테이블 영역만 교체하고 브라우저 URL과 서브 탭 링크를 갱신하며, 해당일 데이터가 없으면 `"데이터가 없습니다."` 빈 상태를 표시한다

### Requirement: Stock Domain Sub-Menu Navigation and Opaque Sticky Sub-Header (RS & New Highs)
시스템은 `종목` 도메인 하위에 `RS 랭킹`(`/stock/rs`)과 `신고가`(`/stock/new-highs`, 정상 봉우리 아웃라인 SVG 아이콘) 소메뉴 네비게이션을 제공해야 하며(SHALL), 데스크톱 상단 Navbar 드롭다운과 상단 완전 불투명(`bg-base-200`) 고정 도메인 서브 헤더(`_domain_subnav.html`, 좌측 가로 스크롤 탭 + 우측 고정 날짜 선택기)를 통해 두 화면을 원클릭으로 전환할 수 있어야 한다(SHALL).

#### Scenario: Desktop navbar stock dropdown and active state
- **WHEN** 사용자가 데스크톱(`768px` 이상)에서 상단 Navbar의 `종목` 메뉴를 탐색한다
- **THEN** `종목` 메뉴는 `/stock/*` 경로에서 활성 상태를 유지하고 드롭다운으로 `RS 랭킹`(`/stock/rs`)과 `신고가`(`/stock/new-highs`) 소메뉴 링크를 제공한다

#### Scenario: Opaque sticky domain sub-navigation bar on desktop and mobile
- **WHEN** 사용자가 `/stock/rs` 또는 `/stock/new-highs` 페이지를 스크롤하거나 탐색한다
- **THEN** 상단 Navbar 바로 아래에 완전 불투명 배경의 고정 서브 헤더(`RS 랭킹` | `신고가` 가로 스크롤 탭 및 우측 기준일 선택기)가 뒤쪽 콘텐츠 비침이나 Sticky 테이블 헤더 겹침 없이 유지되며, 모바일 하단 도크(`시장` | `종목`) 및 좌우 스와이프 네비게이션(`/market` ↔ `/stock/*`)은 기존과 동일하게 동작한다

#### Scenario: Preservation of existing new-high facet filter inside RS dashboard
- **WHEN** 사용자가 `/stock/rs` 대시보드에서 필터 툴바를 확인한다
- **THEN** 기존의 `신고가`(`52WH`/`ATH`) 패싯 필터 칩은 RS 상위권과의 교집합 탐색을 위해 그대로 유지된다

### Requirement: Responsive RS Table Columns and Unified Breakout Badges
시스템은 데스크톱에서 12개 지표 컬럼을, 모바일(`768px` 미만)에서 핵심 3개 컬럼(`종목명`, `등락률(%)`, `RS`)을 표시하고, 종목명 옆에 배타적 우선순위의 신고가 배지(`ATH` > `52WH`)를 렌더링해야 한다(SHALL).

#### Scenario: Exclusive ATH and 52WH badge priority
- **WHEN** 종목의 `is_all_time_high`가 참이다
- **THEN** 종목명 옆에 `ATH` 배지만 표시하고 `52WH` 배지는 중복 표시하지 않으며, `is_all_time_high`가 거짓이고 `is_52w_high`가 참일 때만 `52WH` 배지를 표시한다

#### Scenario: Mobile compact 3-column table layout
- **WHEN** 화면 너비 `768px` 미만 모바일 기기에서 RS 테이블을 조회한다
- **THEN** 테이블 헤더(`thead`)는 숨김 처리되고 `종목명`(코드 및 돌파 배지 포함), `현재가·등락률`(2줄 스택), `RS` 3개 컬럼만 표시되며 나머지 보조 컬럼은 숨김 처리된다

### Requirement: Client-Side Tokenized Search, Facet Filtering, Sorting, and Infinite Scroll
시스템은 로드된 전체 종목 행에 대해 서버 재요청 없이 토큰화 검색창(종목명·코드), 테이블 상단 시장 탭(`전체`/`코스피`/`코스닥`), 패싯 필터(`시가총액`, `신고가`), 12개 컬럼 정렬, 50개 단위 무한 스크롤을 제공해야 한다(SHALL).

#### Scenario: Default 200B KRW market cap filter on load
- **WHEN** 사용자가 `/stock/rs` 대시보드를 처음 로드한다
- **THEN** 기본적으로 `시가총액: 2천억 이상`(`marcap >= 200,000,000,000`) 필터 칩이 검색창 내 활성 토큰으로 적용되고 필터링된 종목 수가 실시간 표시된다

#### Scenario: New-high facet filtering for 52WH and ATH
- **WHEN** 사용자가 `신고가` 필터에서 `52주 신고가 (52WH)` 또는 `역사적 신고가 (ATH)`를 선택한다
- **THEN** `52w` 선택 시 `is_52w_high` 또는 `is_all_time_high` 달성 종목을 모두 표시하고, `all_time` 선택 시 `is_all_time_high` 달성 종목만 즉시 필터링한다

#### Scenario: Column header sort toggle and 50-row infinite scroll
- **WHEN** 사용자가 테이블 컬럼 헤더를 클릭하거나 테이블 하단으로 스크롤한다
- **THEN** 클릭한 컬럼 기준으로 오름차순/내림차순(`▲`/`▼`, 결측치는 하단 배치) 즉시 재정렬되며 화면에는 `50`개 행 단위로 점진적 렌더링된다
