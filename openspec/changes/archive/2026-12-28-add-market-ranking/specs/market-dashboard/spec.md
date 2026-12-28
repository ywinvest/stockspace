# market-dashboard Delta Specification

## MODIFIED Requirements

### Requirement: Market Dashboard Routing and Edge Caching
시스템은 루트 경로(`/`) 요청을 `/market`으로 리다이렉트해야 하며(SHALL), 선택적 `date`(`YYYY-MM-DD`) 쿼리 파라미터를 통한 과거 거래일 조회와 `시장` 도메인 공통 고정 서브 헤더(`partials/market/_subnav.html` → `_domain_subnav.html`: `시장 현황`, `랭킹`)를 지원하고, 앱 셸(`/market`) 및 HTMX 상태 파셜(`/partials/markets/status`) 응답에 차등 엣지 캐싱 헤더를 적용해야 한다(MUST).

#### Scenario: Root path redirect to market dashboard
- **WHEN** 사용자가 `GET /` 경로로 접속한다
- **THEN** 시스템은 `GET /market`으로 HTTP 307 리다이렉트 응답을 반환한다

#### Scenario: Market shell and differentiated HTMX partial edge caching with optional date lookup
- **WHEN** 클라이언트가 선택적 `?date=YYYY-MM-DD`와 함께 `GET /market` 또는 `GET /partials/markets/status`를 요청한다
- **THEN** 페이지 셸은 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600`과 함께 상단 완전 불투명 고정 서브 헤더(`시장 현황`, `랭킹` 가로 스크롤 탭 및 우측 기준일 선택기)를 렌더링하며, 상태 파셜은 해당 기준일 이하 최근 지수 신호 및 RS Top 5를 조회하여 `date` 명시 비어 있지 않은 응답에는 `s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에는 `s-maxage=300, stale-while-revalidate=600`, 데이터가 없는 응답에는 `Cache-Control: no-store` 헤더를 반환하고 `[data-actual-date]`로 기준일 입력기를 동기화한다

### Requirement: Global Navigation and Mobile Swipe View Transitions
시스템은 데스크톱 상단 네비게이션 바에서 `시장` 드롭다운(`시장 현황` `/market`, `랭킹` `/market/ranking`) 및 `종목` 드롭다운(`RS 랭킹` `/stock/rs`, `신고가` `/stock/new-highs`) 이동을 지원하고, 모바일 하단 도크에서 `시장`(`/` → `/market`) 및 `종목`(`/stock/rs`) 2탭 이동과 모바일 뷰포트(`768px` 미만) 좌우 수평 스와이프 제스처·View Transitions 애니메이션을 제공해야 한다(SHALL).

#### Scenario: Desktop market dropdown navigation
- **WHEN** 사용자가 데스크톱 상단 네비게이션 바의 `시장` 메뉴에 마우스를 올리거나 포커스한다
- **THEN** `시장 현황`(`/market`)과 `랭킹`(`/market/ranking`) 하위 메뉴 드롭다운이 표시되며, 현재 경로에 해당하는 항목이 활성 상태로 강조된다

#### Scenario: Mobile swipe transition between Market and Stock pages
- **WHEN** 모바일 뷰포트(`innerWidth < 768`)에서 드로어가 닫힌 상태로 좌우 엣지(`24px`) 및 가로 스크롤/입력 요소를 제외한 영역을 `600ms` 이내에 수평 `70px` 이상(`|dx| > |dy| * 1.5`) 스와이프한다
- **THEN** `/market*`에서 좌측 스와이프 시 `/stock/rs`로, `/stock/*`에서 우측 스와이프 시 `/market`으로 고정 네비게이션 레이어를 유지한 채 View Transitions 슬라이드 전환이 수행된다
