# global-navigation Specification

## Purpose

Stockspace 웹 애플리케이션 전체의 글로벌 내비게이션(데스크톱 상단 Navbar, 모바일 4탭 하단 Dock, 도메인별 모바일 상단 소메뉴 바, 7패널 가로 ViewPager 스와이프 및 준비중 도메인 플레이스홀더 페이지) 동작을 정의합니다.

## Requirements

### Requirement: Desktop Top Navbar and 4-Domain Information Architecture
시스템은 데스크톱(`768px` 이상) 상단 네비게이션 바에서 4개 상위 도메인 — `시장` 드롭다운(`시장 현황` `/market`, `랭킹` `/market/ranking`), `종목` 드롭다운(`RS` `/stock/rs`, `신고가` `/stock/new-highs`, `스크리너` `/stock/screener`), `섹터`(`/sector`), `전략`(`/strategy`) — 이동을 지원하고 현재 경로에 해당하는 메뉴를 활성 상태로 강조해야 한다(SHALL).

#### Scenario: Desktop market and stock dropdown navigation
- **WHEN** 사용자가 데스크톱 상단 네비게이션 바의 `시장` 또는 `종목` 메뉴에 마우스를 올리거나 포커스한다
- **THEN** 해당 도메인의 하위 메뉴 드롭다운과 의미형 듀오톤 아이콘(`시장 현황` 반원 게이지, `랭킹` 3단 시상대+별, `RS` 2곡선 격차, `신고가` 저항선 돌파, `스크리너` 깔때기+추출 포인트)이 표시되며 현재 경로 항목이 활성 상태로 강조된다

#### Scenario: Navigating to coming-soon Sector and Strategy pages on desktop
- **WHEN** 사용자가 데스크톱 상단 네비게이션 바에서 `섹터`(`/sector`) 또는 `전략`(`/strategy`) 링크를 클릭하거나 직접 URL로 접속한다
- **THEN** 각 도메인에 맞는 아이콘·`준비중` 배지·예정 기능 안내가 포함된 공통 플레이스홀더 카드(`_coming_soon.html`)가 렌더링되며 상단 메뉴가 활성 상태로 강조된다

### Requirement: Mobile 4-Tab Bottom Dock and Semantic Duotone Icons
시스템은 모바일 뷰포트(`768px` 미만) 하단 고정 도크(`.mobile-dock`)에서 `시장`(`/market`, 트리맵 히트맵 아이콘), `종목`(`/stock/rs`, 겹친 종목 카드 아이콘), `섹터`(`/sector`, 파이 분할 아이콘), `전략`(`/strategy`, 전술 방패 아이콘) 4개 도메인 탭을 제공하고, 활성 도메인에는 듀오톤 채움(`.dock-icon-fill`)과 `dock-active text-primary` 스타일을 적용하며, 미오픈 준비중 도메인(`섹터`, `전략`)에는 비활성 톤다운(`opacity: 0.55`) 및 아이콘 우상단 초소형 `Soon` 배지를 표시해야 한다(SHALL).

#### Scenario: Tapping a mobile bottom dock domain tab
- **WHEN** 모바일 뷰포트에서 사용자가 하단 도크의 다른 도메인 탭(`시장`, `종목`, `섹터`, `전략`)을 탭한다
- **THEN** 해당 도메인의 마지막 방문 패널(기본값: `시장` → `시장 현황`, `종목` → `RS`, `섹터` → `섹터`, `전략` → `전략`)로 가로 ViewPager가 부드럽게 스크롤 이동하며, 이미 활성화된 도메인 탭을 다시 탭하면 최상단으로 스크롤된다

### Requirement: Mobile 7-Panel Horizontal Swipe ViewPager and Domain-Scoped Sub-Navigation
시스템은 모바일 뷰포트(`768px` 미만)에서 전체 7개 패널(`[시장 현황, 랭킹, RS, 신고가, 스크리너, 섹터, 전략]`)을 CSS Scroll Snap 기반 가로 ViewPager(`#mobile-pager-track`)로 일렬 연결하고, 상단 소메뉴 바(`#mobile-tabs-bar`)에는 현재 활성 도메인의 탭만 노출하며, 데이터 조회가 없는 `섹터`·`전략` 도메인에서는 우측 기준일 선택기(`#mobile-date-wrapper`)를 숨겨야 한다(SHALL).

#### Scenario: Mobile horizontal swipe with live adjacent page preview and native pull-to-refresh
- **WHEN** 모바일 뷰포트(`innerWidth < 768`)에서 사용자가 현재 탭을 조회한 뒤 좌우로 스와이프한다
- **THEN** 좌/우 인접 패널이 `/partials/shells/{tab_key}`를 통해 HTMX로 미리 로드되어 드래그 도중 인접 페이지가 실시간으로 미리 보이며, 문서 기본 세로 스크롤을 유지해 모바일 브라우저 네이티브 Pull-to-Refresh가 정상 동작하고, 스냅 완료 시 URL(`history.replaceState`), `document.title`, 하단 도크 활성 상태 및 탭별 스크롤 위치가 동기화된다

#### Scenario: Mobile boundary swipe across domains (Market ↔ Stock ↔ Sector ↔ Strategy)
- **WHEN** 모바일 뷰포트에서 도메인 경계(`랭킹` ↔ `RS`, `스크리너` ↔ `섹터`, `섹터` ↔ `전략`)를 넘어 스와이프한다
- **THEN** 드래그 중 반대편 도메인의 인접 페이지가 실시간으로 미리 보이며, 경계를 넘으면 상단 소메뉴 바가 활성 도메인 탭만 표시하도록 전환되고, `섹터`·`전략` 진입 시 기준일 선택기가 숨겨지며(`?date=` 미부착) 하단 도크 활성 상태도 함께 동기화된다

### Requirement: Centralized Sub-Menu Status Badges (New / Updated)
시스템은 `app/deps.py`의 전역 `MENU_BADGES` 설정과 공통 매크로(`partials/_menu_badge.html`)를 단일 소스로 사용하여 신규 기능 메뉴(`랭킹`, `신고가`, `스크리너`)에는 로즈 소프트 틴트 둥근 사각 `N` 배지를, 업데이트 메뉴(`RS`)에는 스카이 소프트 틴트 둥근 사각 `U` 배지를 모바일 상단 소메뉴 바·데스크톱 고정 서브 헤더(우상단 위첨자) 및 데스크톱 Navbar 드롭다운(우측 정렬)에 일관되게 표시해야 한다(SHALL).

#### Scenario: Rendering and maintaining sub-menu N/U badges from single config
- **WHEN** 사용자가 모바일 또는 데스크톱에서 `시장` 및 `종목` 도메인 메뉴를 탐색한다
- **THEN** `랭킹`·`신고가`·`스크리너`에는 `N`(신규 기능) 배지가, `RS`에는 `U`(업데이트) 배지가 Light/Dark 테마 대비를 유지하며 노출되고, `MENU_BADGES`에서 해당 키를 제거하면 3개 내비게이션 영역에서 동시에 비노출된다

### Requirement: Unified Missing-Data Date State Across Data Pages
시스템은 기준일 선택기를 사용하는 5개 데이터 페이지(`시장 현황`, `랭킹`, `RS`, `신고가`, `스크리너`)에서 선택한 날짜에 시세 데이터가 존재하지 않을 때(주말·공휴일 또는 데이터 미적재일) 공통 파셜(`partials/_no_data_date.html`)을 사용하여 일관된 빈 상태 카드(`"{date} 데이터가 없습니다"`, `"휴장일이거나 아직 시세 데이터가 반영되지 않았습니다."`)와 원클릭 `"최근 데이터 보기 ({fallback_date})"` 이동 버튼을 표시하고, 정상 거래일의 필터 조건 불일치 빈 상태와 명확히 구분해야 한다(SHALL).

#### Scenario: Selecting a date with no market data across any of the 5 data pages
- **WHEN** 사용자가 날짜 선택기 또는 `?date=` 쿼리로 시세 데이터가 없는 날짜(예: `2026-02-01`)를 조회한다
- **THEN** 5개 페이지 모두 `data-no-data-date-state="true"` 공통 빈 상태 카드를 표시하며, 직전(또는 최신) 데이터 적재일(`fallback_date`)이 존재하면 `data-select-date="{fallback_date}"` 버튼을 클릭해 데스크톱·모바일 날짜 입력기와 URL 및 데이터를 즉시 해당 일자로 갱신할 수 있다

#### Scenario: Valid trading day with zero filter matches remains distinct
- **WHEN** 시세 데이터가 존재하는 정상 거래일에서 스크리너 필터 조건에 맞는 종목이 0건이거나 신고가 돌파 종목이 0건이다
- **THEN** 시스템은 데이터 미존재 빈 상태 대신 각 페이지 고유의 조건 불일치 안내(스크리너 `"선택한 조건에 해당하는 종목이 없습니다."` + `"필터 초기화"` 버튼, 신고가 0건 대시보드)를 유지한다

