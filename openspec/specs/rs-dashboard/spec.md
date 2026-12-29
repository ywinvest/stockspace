# rs-dashboard Specification

## Purpose

전 종목의 수정주가 기반 상대강도(RS) 순위와 돌파 상태(`ATH`/`52WH`)를 날짜별로 조회하고, 브라우저 메모리 상에서 검색·패싯 필터링·컬럼 정렬·무한 스크롤로 즉시 탐색하는 RS 대시보드 동작을 정의합니다.

## Requirements

### Requirement: RS Dashboard Routing, Lazy Loading, and Caching
시스템은 `/rs` 및 `/stock` 접근을 정규 경로 `/stock/rs`로 리다이렉트해야 하며(SHALL), 페이지 셸(`/stock/rs`)과 HTMX 콘텐츠 파셜(`/partials/stocks/rs`)에 차등 엣지 캐싱을 적용해야 한다(MUST).

#### Scenario: Legacy route redirect preserving date query
- **WHEN** 사용자가 `/rs` 또는 `/stock`(선택적 `?date=YYYY-MM-DD` 포함)으로 접속한다
- **THEN** 시스템은 동일한 `date` 쿼리 파라미터를 유지한 채 `/stock/rs`로 HTTP 307 리다이렉트한다

#### Scenario: Asynchronous HTMX dashboard loading and cache headers
- **WHEN** `/stock/rs` 페이지가 로드되어 `GET /partials/stocks/rs`를 호출한다
- **THEN** 페이지 셸은 최신 거래일을 `date`로 주입하고 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600`을 반환하며, 콘텐츠 파셜은 `date`가 명시된 비어 있지 않은 응답에 `Cache-Control: public, s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에 `s-maxage=300, stale-while-revalidate=600`, 빈 응답에 `no-store` 헤더와 함께 `RS 80+` 컴팩트 요약 카드 및 종목 목록을 반환한다

### Requirement: Trade Date Selection and Effective Date Sync
시스템은 공통 고정 도메인 서브 헤더(`_domain_subnav.html`) 우측의 날짜 선택기를 통해 `date` 파라미터 미지정 시 데이터가 존재하는 최신 거래일을 자동 조회해 동기화하고, 날짜 변경 시 부분 갱신과 URL 히스토리 및 서브 탭 링크(`?date=`) 업데이트를 수행해야 한다(SHALL).

#### Scenario: Default latest trading date synchronization in sticky domain subnav
- **WHEN** 사용자가 `date` 쿼리 없이 `/stock/rs`에 진입하여 파셜이 스왑된다
- **THEN** 고정 도메인 서브 헤더의 날짜 선택기(`input[name="date"]`) 값과 소메뉴 탭 링크가 실제 렌더링된 최신 영업일(`input[data-actual-date]`)로 자동 동기화되며, 대시보드 내에 중복 날짜 입력기는 노출되지 않는다

#### Scenario: User selects a specific historical date
- **WHEN** 사용자가 고정 도메인 서브 헤더의 날짜 선택기에서 특정 날짜(`YYYY-MM-DD`)를 변경한다
- **THEN** HTMX가 `/partials/stocks/rs?date=YYYY-MM-DD`로 콘텐츠 영역만 교체하고 브라우저 URL과 서브 탭 링크를 갱신하며, 해당일 데이터가 없으면 빈 상태를 표시한다

### Requirement: Stock Domain Sub-Menu Navigation and Opaque Sticky Sub-Header (RS, New Highs, and Screener)
시스템은 `종목` 도메인 하위에 `RS`(`/stock/rs`, 2곡선 격차 아이콘), `신고가`(`/stock/new-highs`, 저항선 돌파 아이콘), `스크리너`(`/stock/screener`, 깔때기+추출 포인트 아이콘) 소메뉴 네비게이션을 제공해야 하며(SHALL), 데스크톱 상단 Navbar 드롭다운과 상단 완전 불투명(`bg-base-200`) 고정 도메인 서브 헤더(`_domain_subnav.html`, 좌측 가로 스크롤 탭 + 우측 고정 날짜 선택기)를 통해 세 화면을 원클릭으로 전환할 수 있어야 한다(SHALL).

#### Scenario: Desktop navbar stock dropdown and active state
- **WHEN** 사용자가 데스크톱(`768px` 이상)에서 상단 Navbar의 `종목` 메뉴를 탐색한다
- **THEN** `종목` 메뉴는 `/stock/*` 경로에서 활성 상태를 유지하고 드롭다운으로 `RS`(`/stock/rs`), `신고가`(`/stock/new-highs`), `스크리너`(`/stock/screener`) 소메뉴 링크를 제공한다

#### Scenario: Opaque sticky domain sub-navigation bar on desktop and mobile
- **WHEN** 사용자가 `/stock/rs`, `/stock/new-highs`, 또는 `/stock/screener` 페이지를 스크롤하거나 탐색한다
- **THEN** 상단 Navbar 바로 아래에 완전 불투명 배경의 고정 서브 헤더(`RS` | `신고가` | `스크리너` 탭 및 우측 기준일 선택기)가 뒤쪽 콘텐츠 비침 없이 유지되며, 모바일(`768px` 미만)에서는 `RS` ↔ `신고가` ↔ `스크리너` 및 `랭킹` ↔ `RS` 도메인 경계를 실시간 미리보기 가로 ViewPager로 스와이프 전환하고 하단 도크(`시장` | `종목`) 상태를 동기화한다

### Requirement: RS 80+ Leader Universe and Momentum Acceleration Definition
시스템은 `rs_leader_stocks` Tinybird 파이프를 통해 지정 거래일(`target_date`)의 보통주(스팩 `.*스팩.*` 및 비보통주 코드 `.*[579KLMNO]$` 제외) 중 거래정지(`amount == 0`)가 아니고 `rs >= 80`인 종목을 `RS 80+` 주도주 풀로 정의해야 하며(SHALL), 이 중 `rs_6m > 0 AND rs_1m > rs_3m AND rs_3m > rs_6m`을 모두 충족하는 종목을 `RS 가속`(`is_rs_accelerating`)으로 판정해야 한다(MUST).

#### Scenario: Strict RS acceleration check excluding missing 6M RS
- **WHEN** 종목의 `rs >= 80`이지만 상장 기간 부족 등으로 `rs_6m <= 0`이다
- **THEN** `rs_3m > rs_6m` 조건만으로 오탐하지 않고 `is_rs_accelerating`을 `False`로 판정한다

#### Scenario: Default RS leader ordering
- **WHEN** `rs_leader_stocks` 파이프가 당일 `RS 80+` 종목을 반환한다
- **THEN** `rs DESC, rs_1m DESC, rs_3m DESC, rs_6m DESC, rs_12m DESC, marcap DESC` 순으로 정렬되고 `1`부터 순차적인 `rs_rank`를 부여한다

### Requirement: Compact RS Summary Card with KPI Tiles and Distribution Filters
시스템은 `/stock/rs` 1단에 클릭 가능한 KPI 타일 2개(`RS 80+`, `RS 가속` + `RS 80+` 대비 비중 `%`)와 클릭 가능한 3종 가로 분포 막대(`시장`, `거래대금`, `시가총액`)로 구성된 컴팩트 요약 카드를 제공해야 한다(SHALL).

#### Scenario: Interactive KPI tile filtering between RS 80+ and RS Accelerating
- **WHEN** 사용자가 1단 요약 카드의 `RS 가속` KPI 타일을 클릭한다
- **THEN** 서버 재요청 없이 아래 종목 목록이 `is_rs_accelerating == True` 종목만 표시하도록 즉시 필터링되고, 3종 분포 막대(`시장`, `거래대금`, `시가총액`) 카운트도 `RS 가속` 기준으로 실시간 재계산된다

#### Scenario: Distribution bar bucket filtering and reset
- **WHEN** 사용자가 `시장`(`KOSPI`/`KOSDAQ`), `거래대금`(`~100억`/`~500억`/`500억+`), `시가총액`(`~2천억`/`~1조`/`1조+`) 구간 중 하나 이상을 클릭한다
- **THEN** 교집합 조건에 해당하는 종목만 즉시 표시되고 `표시 N 종목` 및 `필터 초기화` 상태 바가 노출되며, `필터 초기화` 클릭 시 모든 필터가 기본(`RS 80+` 전체) 상태로 복원된다

### Requirement: Responsive RS Table Columns, Card View, Sorting, and Infinite Scroll
시스템은 `RS 80+` 주도주 목록을 아이콘 전용 `테이블` / `카드` 보기 전환(`localStorage` 유지, 기본값 `테이블`)과 50건 단위 무한 스크롤(`<template>` 기반 지연 렌더링 + `IntersectionObserver`)로 제공해야 하며(SHALL), 테이블 뷰에서는 데스크톱 12개 정렬 가능 컬럼(`window.TableSort`)과 모바일(`768px` 미만) 핵심 3개 컬럼(`종목명`, `현재가·등락률`, `RS`)을, 카드 뷰에서는 `1/2/3열` 반응형 그리드와 기간별 RS(`1M · 3M · 6M · 12M`)를 표시하고, 종목명 옆에 `가속` 및 배타적 우선순위의 신고가 배지(`ATH` > `52WH`)를 렌더링해야 한다(SHALL).

#### Scenario: Exclusive ATH and 52WH badge priority with RS acceleration badge
- **WHEN** `RS 80+` 종목이 렌더링된다
- **THEN** `is_rs_accelerating`이 참이면 `가속` 배지를 표시하고, `is_all_time_high`가 참이면 `ATH` 배지만(`52WH` 중복 제외), `is_all_time_high`가 거짓이고 `is_52w_high`가 참일 때만 `52WH` 배지를 표시한다

#### Scenario: View mode toggle persistence between table and card views
- **WHEN** 사용자가 2단 우측 상단의 아이콘 전용 보기 전환 버튼으로 `테이블`과 `카드` 모드를 전환한다
- **THEN** 선택 상태가 `localStorage('rsViewMode')`에 저장되어 재방문 시 유지되며, 기본값은 `테이블` 뷰이다

#### Scenario: Column header sorting and 50-item infinite scroll
- **WHEN** 사용자가 `/stock/rs`에 진입하거나 테이블 컬럼 헤더를 클릭하거나 목록 하단(`#rs-scroll-sentinel`)으로 스크롤한다
- **THEN** 초기 렌더링과 정렬·필터 변경 시 상위 `50`건만 즉시 DOM에 마운트되고, 하단 도달 시 `50`건 단위로 점진적 추가 렌더링된다

#### Scenario: Mobile compact 3-column table layout
- **WHEN** 화면 너비 `768px` 미만 모바일 기기에서 RS 테이블 뷰를 조회한다
- **THEN** 테이블 헤더(`thead`)는 숨김 처리되고 `종목명`(시장·코드·가속/돌파 배지 포함), `현재가·등락률`(2줄 스택), `RS` 3개 컬럼만 표시되며 나머지 보조 컬럼은 숨김 처리된다
