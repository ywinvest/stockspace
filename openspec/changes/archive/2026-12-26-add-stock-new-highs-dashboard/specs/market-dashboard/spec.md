# market-dashboard Delta Specification

## MODIFIED Requirements

### Requirement: Market Dashboard Routing and Edge Caching
시스템은 루트 경로(`/`) 요청을 `/market`으로 리다이렉트해야 하며(SHALL), 선택적 `date`(`YYYY-MM-DD`) 쿼리 파라미터를 통한 과거 거래일 조회와 공통 고정 도메인 서브 헤더(`_domain_subnav.html`)를 지원하고, 앱 셸(`/market`) 및 HTMX 상태 파셜(`/partials/markets/status`) 응답에 차등 엣지 캐싱 헤더를 적용해야 한다(MUST).

#### Scenario: Root path redirect to market dashboard
- **WHEN** 사용자가 `GET /` 경로로 접속한다
- **THEN** 시스템은 `GET /market`으로 HTTP 307 리다이렉트 응답을 반환한다

#### Scenario: Market shell and differentiated HTMX partial edge caching with optional date lookup
- **WHEN** 클라이언트가 선택적 `?date=YYYY-MM-DD`와 함께 `GET /market` 또는 `GET /partials/markets/status`를 요청한다
- **THEN** 페이지 셸은 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600`과 함께 상단 완전 불투명 고정 서브 헤더(`시장 현황` 가로 스크롤 탭 및 우측 기준일 선택기)를 렌더링하며, 상태 파셜은 해당 기준일 이하 최근 지수 신호 및 RS Top 5를 조회하여 `date` 명시 비어 있지 않은 응답에는 `s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에는 `s-maxage=300, stale-while-revalidate=600`, 데이터가 없는 응답에는 `Cache-Control: no-store` 헤더를 반환하고 `[data-actual-date]`로 기준일 입력기를 동기화한다
