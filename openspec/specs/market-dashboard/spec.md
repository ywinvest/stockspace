# market-dashboard Specification

## Purpose

한국 주식 시장(KOSPI, KOSDAQ)의 일일 추세 건강도 신호(양호·주의·경고)와 시장별 상대강도(RS) 상위 주도주를 한눈에 파악하고 종목 화면으로 즉시 전환할 수 있는 하향식(Top-down) 시장 대시보드 동작을 정의합니다.

## Requirements

### Requirement: Market Dashboard Routing and Edge Caching
시스템은 루트 경로(`/`) 요청을 `/market`으로 리다이렉트해야 하며(SHALL), 선택적 `date`(`YYYY-MM-DD`) 쿼리 파라미터를 통한 과거 거래일 조회와 `시장` 도메인 공통 고정 서브 헤더(`partials/market/_subnav.html` → `_domain_subnav.html`: `시장 현황`, `랭킹`)를 지원하고, 앱 셸(`/market`) 및 HTMX 상태 파셜(`/partials/markets/status`) 응답에 차등 엣지 캐싱 헤더를 적용해야 한다(MUST).

#### Scenario: Root path redirect to market dashboard
- **WHEN** 사용자가 `GET /` 경로로 접속한다
- **THEN** 시스템은 `GET /market`으로 HTTP 307 리다이렉트 응답을 반환한다

#### Scenario: Market shell and differentiated HTMX partial edge caching with optional date lookup
- **WHEN** 클라이언트가 선택적 `?date=YYYY-MM-DD`와 함께 `GET /market` 또는 `GET /partials/markets/status`를 요청한다
- **THEN** 페이지 셸은 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600`과 함께 상단 완전 불투명 고정 서브 헤더(`시장 현황`, `랭킹` 가로 스크롤 탭 및 우측 기준일 선택기)를 렌더링하며, 상태 파셜은 해당 기준일 이하 최근 지수 신호 및 RS Top 5를 조회하여 `date` 명시 비어 있지 않은 응답에는 `s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에는 `s-maxage=300, stale-while-revalidate=600`, 데이터가 없는 응답에는 `Cache-Control: no-store` 헤더를 반환하고 `[data-actual-date]`로 기준일 입력기를 동기화한다

### Requirement: Market Trend Signal Classification
시스템은 KOSPI와 KOSDAQ 각각의 최신 일봉 지표(`close`, `ma5`, `ma20`, `adx`=`adx14`, `di`=`+DI > -DI`)를 기준으로 시장 신호를 `green`(양호🟢), `yellow`(주의🟡), `red`(경고🔴) 중 하나로 분류하고 직전 거래일 대비 유지·전환 상태를 산출해야 한다(SHALL).

#### Scenario: Green market signal
- **WHEN** 지수의 `close > ma20`, `di == True`, `adx >= 25`, 그리고 `close > ma5` 조건이 모두 충족된다
- **THEN** 시스템은 시장 신호를 `green`(`양호🟢`)으로 판정한다

#### Scenario: Yellow market signal
- **WHEN** 지수의 `close > ma20`, `di == True`, `adx >= 20` 조건을 충족하면서 `20 <= adx < 25` 이거나 `close <= ma5`이다
- **THEN** 시스템은 시장 신호를 `yellow`(`주의🟡`)로 판정한다

#### Scenario: Red market signal or insufficient data fallback
- **WHEN** `close <= ma20`, `adx < 20`, 또는 `di == False` 중 하나라도 해당하거나 조회된 지수 이력이 2거래일 미만이다
- **THEN** 시스템은 시장 신호를 `red`(`경고🔴`, 데이터 부족 시 오류 상태 포함)로 판정한다

#### Scenario: Signal persistence and transition message
- **WHEN** 당일 신호와 직전 거래일 신호를 비교한다
- **THEN** 동일하면 `"{당일신호} 유지"`, 다르면 `"{전일신호} ➡ {당일신호} 전환"` 상태 메시지를 생성한다

### Requirement: Market RS Top 5 and Top Gainer Display
시스템은 최신 RS 기준일의 KOSPI 및 KOSDAQ 보통주 중 시가총액 2,000억 원 이상(`marcap >= 200000000000`)이며 스팩·비보통주를 제외한 상위 5개 RS 종목을 조회하고, 당일 등락률(`changes_ratio`)이 가장 높은 1종목을 대표 주도주로 강조 표시해야 한다(SHALL).

#### Scenario: Desktop RS Top 5 list and breakout badges
- **WHEN** 데스크톱(`lg` 이상) 뷰포트에서 시장 상태 카드가 렌더링된다
- **THEN** 시장별로 `rs`, `rs_1m`, `rs_3m`, `rs_6m`, `rs_12m` 내림차순 상위 5개 종목의 RS 배지, 종목명, 돌파 배지(`ATH` 우선, 아니면 `52WH`), 등락률이 표시된다

#### Scenario: Mobile single top-gainer highlight
- **WHEN** 모바일(`lg` 미만) 뷰포트에서 시장 상태 카드가 렌더링된다
- **THEN** 각 시장의 RS Top 5 중 당일 `changes_ratio`가 가장 높은 `is_top_gainer` 종목 1개만 종가·등락률·돌파 배지와 함께 강조 표시된다

### Requirement: Global Navigation and Mobile Horizontal Swipe ViewPager
시스템은 데스크톱 상단 네비게이션 바에서 `시장` 드롭다운(`시장 현황` `/market`, `랭킹` `/market/ranking`) 및 `종목` 드롭다운(`RS` `/stock/rs`, `신고가` `/stock/new-highs`, `스크리너` `/stock/screener`) 이동을 지원하고, 모바일 뷰포트(`768px` 미만)에서는 하단 도크(`시장` | `종목`), 도메인별 고정 상단 소메뉴 바(`시장`: `시장 현황` | `랭킹`, `종목`: `RS` | `신고가` | `스크리너` 및 우측 공용 기준일 선택기), 그리고 전체 5개 탭(`[시장 현황, 랭킹, RS, 신고가, 스크리너]`)을 일렬로 연결한 CSS Scroll Snap 기반 가로 ViewPager(`#mobile-pager-track`)를 제공해야 한다(SHALL).

#### Scenario: Desktop market dropdown navigation
- **WHEN** 사용자가 데스크톱 상단 네비게이션 바의 `시장` 메뉴에 마우스를 올리거나 포커스한다
- **THEN** `시장 현황`(`/market`)과 `랭킹`(`/market/ranking`) 하위 메뉴 드롭다운이 표시되며, 현재 경로에 해당하는 항목이 활성 상태로 강조된다

#### Scenario: Mobile horizontal swipe with live adjacent page preview and domain-scoped subnav
- **WHEN** 모바일 뷰포트(`innerWidth < 768`)에서 사용자가 현재 탭을 조회한 뒤 좌우로 스와이프한다
- **THEN** 좌/우 인접 패널이 `/partials/shells/{tab_key}`를 통해 HTMX로 미리 로드되어 드래그 도중 인접 페이지의 실제 콘텐츠가 실시간으로 미리 보이며, 동일 도메인 내 이동(`시장 현황` ↔ `랭킹`, `RS` ↔ `신고가` ↔ `스크리너`) 시 상단 소메뉴 인디케이터가 드래그 진행률에 맞춰 1:1로 보간 이동하고, 스냅 완료 시 URL(`history.replaceState`), `document.title`, 하단 도크 활성 상태 및 각 패널의 독립 세로 스크롤 위치가 유지·동기화된다

#### Scenario: Mobile boundary swipe between Market last sub-menu and Stock first sub-menu
- **WHEN** 모바일 뷰포트에서 `시장`의 마지막 소메뉴(`랭킹`)에서 다음 방향으로 스와이프하거나 `종목`의 첫 번째 소메뉴(`RS`)에서 이전 방향으로 스와이프한다
- **THEN** 드래그 중 반대편 도메인의 인접 페이지(`랭킹` ↔ `RS`)가 실시간으로 미리 보이며, 경계를 넘어 전환되면 상단 소메뉴 바가 활성 도메인의 소메뉴만 표시하도록(`시장 현황` | `랭킹` ↔ `RS` | `신고가` | `스크리너`) 전환되고 하단 도크 활성 탭(`시장` ↔ `종목`)도 함께 동기화된다

#### Scenario: Inner horizontal scroll protection on mobile ViewPager
- **WHEN** 사용자가 모바일 패널 내부의 가로 스크롤 영역(테이블, 필터 칩 등 `.overflow-x-auto`)을 좌우로 스크롤한다
- **THEN** `overscroll-behavior-x: contain`으로 내부 가로 스크롤이 우선 처리되어 의도치 않은 페이지 전환을 방지한다

