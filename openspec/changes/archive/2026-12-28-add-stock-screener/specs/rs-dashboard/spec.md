# rs-dashboard Delta Specification

## MODIFIED Requirements

### Requirement: Stock Domain Sub-Menu Navigation and Opaque Sticky Sub-Header (RS & New Highs)
시스템은 `종목` 도메인 하위에 `RS`(`/stock/rs`), `신고가`(`/stock/new-highs`, 정상 봉우리 아웃라인 SVG 아이콘), `스크리너`(`/stock/screener`) 소메뉴 네비게이션을 제공해야 하며(SHALL), 데스크톱 상단 Navbar 드롭다운과 상단 완전 불투명(`bg-base-200`) 고정 도메인 서브 헤더(`_domain_subnav.html`, 좌측 가로 스크롤 탭 + 우측 고정 날짜 선택기)를 통해 세 화면을 원클릭으로 전환할 수 있어야 한다(SHALL).

#### Scenario: Desktop navbar stock dropdown and active state
- **WHEN** 사용자가 데스크톱(`768px` 이상)에서 상단 Navbar의 `종목` 메뉴를 탐색한다
- **THEN** `종목` 메뉴는 `/stock/*` 경로에서 활성 상태를 유지하고 드롭다운으로 `RS`(`/stock/rs`), `신고가`(`/stock/new-highs`), `스크리너`(`/stock/screener`) 소메뉴 링크를 제공한다

#### Scenario: Opaque sticky domain sub-navigation bar on desktop and mobile
- **WHEN** 사용자가 `/stock/rs`, `/stock/new-highs`, 또는 `/stock/screener` 페이지를 스크롤하거나 탐색한다
- **THEN** 상단 Navbar 바로 아래에 완전 불투명 배경의 고정 서브 헤더(`RS` | `신고가` | `스크리너` 가로 스크롤 탭 및 우측 기준일 선택기)가 뒤쪽 콘텐츠 비침 없이 유지되며, 모바일 하단 도크(`시장` | `종목`) 및 좌우 스와이프 네비게이션(`/market*` ↔ `/stock/*`)은 기존과 동일하게 동작한다
