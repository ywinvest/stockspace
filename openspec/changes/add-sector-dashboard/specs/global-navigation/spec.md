## MODIFIED Requirements

### Requirement: Desktop Top Navbar and 4-Domain Information Architecture
시스템은 데스크톱(`768px` 이상) 상단 네비게이션 바에서 4개 상위 도메인 — `시장` 드롭다운(`시장 현황` `/market`, `랭킹` `/market/ranking`), `종목` 드롭다운(`RS` `/stock/rs`, `신고가` `/stock/new-highs`, `스크리너` `/stock/screener`), `섹터`(`/sector`, 정식 오픈 + `N` 배지), `전략`(`/strategy`, 준비중 `Soon` 배지) — 이동을 지원하고 현재 경로에 해당하는 메뉴를 활성 상태로 강조해야 한다(SHALL).

#### Scenario: Navigating to active Sector page and coming-soon Strategy page on desktop
- **WHEN** 사용자가 데스크톱 상단 네비게이션 바에서 `섹터`(`/sector`)를 클릭한다
- **THEN** `Soon` 배지 없이 정식 섹터 대시보드(기준일 선택기, WICS 트리맵 및 산업군 랭킹 테이블)가 렌더링되며, `전략`(`/strategy`)은 기존 준비중 플레이스홀더 카드(`_coming_soon.html`)를 유지한다

### Requirement: Mobile 4-Tab Bottom Dock and Semantic Duotone Icons
시스템은 모바일 뷰포트(`768px` 미만) 하단 고정 도크(`.mobile-dock`)에서 `시장`(`/market`), `종목`(`/stock/rs`), `섹터`(`/sector`), `전략`(`/strategy`) 4개 도메인 탭을 제공하고, 정식 오픈된 `시장`·`종목`·`섹터`에는 정상 대비 스타일을, 미오픈 준비중 도메인(`전략`)에만 비활성 톤다운(`opacity: 0.55`) 및 `Soon` 배지를 표시해야 한다(SHALL).

### Requirement: Mobile 7-Panel Horizontal Swipe ViewPager and Domain-Scoped Sub-Navigation
시스템은 모바일 뷰포트(`768px` 미만)에서 전체 7개 패널(`[시장 현황, 랭킹, RS, 신고가, 스크리너, 섹터, 전략]`)을 가로 ViewPager로 연결하고, 데이터 조회가 있는 `시장`·`종목`·`섹터` 도메인에서는 우측 기준일 선택기(`#mobile-date-wrapper`)와 `?date=` 파라미터를 활성화하며, 준비중인 `전략` 도메인에서만 기준일 선택기를 숨겨야 한다(SHALL).

### Requirement: Unified Missing-Data Date State Across Data Pages
시스템은 기준일 선택기를 사용하는 6개 데이터 페이지(`시장 현황`, `랭킹`, `RS`, `신고가`, `스크리너`, `섹터`)에서 선택한 날짜에 데이터가 존재하지 않을 때 공통 파셜(`partials/_no_data_date.html`)을 사용하여 일관된 빈 상태 카드와 원클릭 최근 데이터 이동 버튼을 표시해야 한다(SHALL).
