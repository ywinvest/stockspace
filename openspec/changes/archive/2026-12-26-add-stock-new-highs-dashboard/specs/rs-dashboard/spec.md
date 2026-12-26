# rs-dashboard Delta Specification

## MODIFIED Requirements

### Requirement: Trade Date Selection and Effective Date Sync
시스템은 공통 고정 도메인 서브 헤더(`_domain_subnav.html`) 우측의 날짜 선택기를 통해 `date` 파라미터 미지정 시 데이터가 존재하는 최신 거래일을 자동 조회해 동기화하고, 날짜 변경 시 부분 갱신과 URL 히스토리 및 서브 탭 링크(`?date=`) 업데이트를 수행해야 한다(SHALL).

#### Scenario: Default latest trading date synchronization in sticky domain subnav
- **WHEN** 사용자가 `date` 쿼리 없이 `/stock/rs`에 진입하여 테이블 파셜이 스왑된다
- **THEN** 고정 도메인 서브 헤더의 날짜 선택기(`input[name="date"]`) 값과 소메뉴 탭 링크가 실제 렌더링된 최신 영업일(`input[data-actual-date]`)로 자동 동기화되며, 테이블 필터 툴바 내에 중복 날짜 입력기는 노출되지 않는다

#### Scenario: User selects a specific historical date
- **WHEN** 사용자가 고정 도메인 서브 헤더의 날짜 선택기에서 특정 날짜(`YYYY-MM-DD`)를 변경한다
- **THEN** HTMX가 `/partials/stocks/rs?date=YYYY-MM-DD`로 테이블 영역만 교체하고 브라우저 URL과 서브 탭 링크를 갱신하며, 해당일 데이터가 없으면 `"데이터가 없습니다."` 빈 상태를 표시한다

## ADDED Requirements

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
