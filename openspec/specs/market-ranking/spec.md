# market-ranking Specification

## Purpose

`시장 > 랭킹`(`/market/ranking`)에서 추세추종 기준(`RS` 기본)과 핵심 시장 수급·규모·등락 지표(`거래대금`, `상승`, `하락`, `거래량`, `시가총액`)별 상위 50개 종목을 시장 구분(`전체`, `코스피`, `코스닥`)과 기준일(`date`)에 따라 간략하게 조회하는 동작을 정의합니다.

## Requirements

### Requirement: Market Ranking Page Routing and Edge Caching
시스템은 `/market/ranking` 페이지 셸과 `/partials/markets/ranking` HTMX 파셜 엔드포인트를 제공해야 하며(SHALL), 선택적 쿼리 파라미터 `date`(`YYYY-MM-DD`), `tab`(`rs` | `amount` | `gainers` | `losers` | `volume` | `marcap`, 기본값 `rs`), `market`(`ALL` | `KOSPI` | `KOSDAQ`, 기본값 `ALL`)을 허용하고 차등 엣지 캐싱 헤더를 적용해야 한다(MUST).

#### Scenario: Default market ranking page shell load
- **WHEN** 사용자가 쿼리 파라미터 없이 `GET /market/ranking`에 접속한다
- **THEN** 시스템은 `tab=rs`, `market=ALL`을 기본 상태로 설정하고 최신 거래일(`get_latest_rs_date()`)을 기준일로 채운 페이지 셸을 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600` 헤더와 함께 반환한다

#### Scenario: Invalid tab or market query parameter fallback
- **WHEN** 클라이언트가 허용되지 않은 `tab` 또는 `market` 값으로 `/market/ranking` 또는 `/partials/markets/ranking`을 요청한다
- **THEN** 시스템은 오류를 발생시키지 않고 각각 기본값(`tab=rs`, `market=ALL`)으로 안전하게 폴백하여 응답한다

#### Scenario: Differentiated edge caching for ranking partial
- **WHEN** 클라이언트가 `GET /partials/markets/ranking`을 요청한다
- **THEN** 시스템은 `date` 명시 비어 있지 않은 응답에는 `s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에는 `s-maxage=300, stale-while-revalidate=600`, 데이터가 없는 응답에는 `Cache-Control: no-store` 헤더를 반환하고 `[data-actual-date]`로 기준일 입력기를 동기화한다

### Requirement: Ordinary Stock Universe and Ranking Metric Sorting Rules
시스템은 `market_ranking_stocks` Tinybird 파이프를 통해 지정 거래일(`target_date`)의 보통주(스팩 `.*스팩.*` 및 비보통주 코드 `.*[579KLMNO]$` 제외)를 대상으로 6개 기준별 필터·정렬 규칙을 적용해 상위 `limit`(기본 `50`)개 종목을 반환해야 한다(SHALL).

#### Scenario: RS ranking (default tab)
- **WHEN** `metric == 'rs'`로 조회한다
- **THEN** `krx_daily_adjusted_stocks`의 유효한 상대강도(`rs > 0`)를 가진 종목만 대상으로 `rs DESC, rs_1m DESC, rs_3m DESC, rs_6m DESC, rs_12m DESC, marcap DESC` 순으로 상위 50개를 반환한다

#### Scenario: Trading value (거래대금) and volume (거래량) rankings
- **WHEN** `metric == 'amount'` 또는 `metric == 'volume'`으로 조회한다
- **THEN** 거래정지 종목(`amount == 0` 또는 `volume == 0`)을 제외하고 각각 `amount > 0` (`amount DESC, marcap DESC`), `volume > 0` (`volume DESC, amount DESC`) 순으로 상위 50개를 반환한다

#### Scenario: Gainers (상승) and losers (하락) rankings
- **WHEN** `metric == 'gainers'` 또는 `metric == 'losers'`로 조회한다
- **THEN** 거래정지 종목(`volume == 0`)을 제외하고, `gainers`는 `changes_ratio > 0` 조건으로 `changes_ratio DESC, amount DESC`, `losers`는 `changes_ratio < 0` 조건으로 `changes_ratio ASC, amount DESC` 순으로 상위 50개를 반환한다

#### Scenario: Market cap (시가총액) ranking and newly listed stocks without RS
- **WHEN** `metric == 'marcap'`(또는 RS 외 지표)으로 조회할 때 신규 상장 등으로 `krx_daily_adjusted_stocks` 행이 없는 종목이 포함된다
- **THEN** `ANY LEFT JOIN`으로 종목을 누락하지 않고 `marcap > 0` (`marcap DESC`) 순으로 상위 50개를 반환하며, RS 및 전일 기준 최고가가 없는 종목은 `rs = 0`, `prev_high_52w = 0`, `prev_high_all_time = 0`으로 안전하게 기본값을 채운다

#### Scenario: Market scope filtering
- **WHEN** `market_name`이 `KOSPI` 또는 `KOSDAQ`으로 지정된다
- **THEN** 해당 시장 종목만 필터링한 뒤 상위 50개를 산출하며, `ALL`(또는 미지정)일 때는 전체 시장 통합 상위 50개를 산출한다

### Requirement: Interactive Tab Switching with Preserved Date and URL State
시스템은 기준 탭(`RS`, `거래대금`, `상승`, `하락`, `거래량`, `시가총액`), 시장 탭(`전체`, `코스피`, `코스닥`), 그리고 상단 고정 서브 헤더의 기준일 선택기 변경 시 서로의 현재 선택 상태를 유지한 채 HTMX로 랭킹 테이블을 갱신해야 한다(SHALL).

#### Scenario: Switching metric tab or market tab preserves current date
- **WHEN** 사용자가 특정 기준일(예: `2026-12-24`)이 선택된 상태에서 `거래대금` 탭 또는 `코스닥` 탭을 클릭한다
- **THEN** 시스템은 현재 `date`, `tab`, `market` 값을 모두 포함해 `GET /partials/markets/ranking`을 HTMX 요청하고, 브라우저 URL 쿼리 스트링(`tab`, `market`, `date`)을 동기화한다

#### Scenario: Changing date picker preserves active metric and market tabs
- **WHEN** 사용자가 `상승` 탭과 `코스피` 탭이 활성화된 상태에서 상단 기준일 입력기를 변경한다
- **THEN** 시스템은 `tab=gainers`, `market=KOSPI`와 새 `date`를 함께 전달하여 해당 기준일의 코스피 상승률 Top 50을 렌더링한다

### Requirement: Responsive High-Density Ranking Table with Trend-Following Badges
시스템은 순위(`1`~`50`), 종목명, 시장 구분, 추세추종 배지(`RS`, `ATH`/`52WH`), 현재가, 등락률 및 활성 기준 지표를 반응형으로 표시해야 하며(SHALL), 모바일에서는 3열 초간략 레이아웃으로 가독성을 유지해야 한다(MUST).

#### Scenario: Trend-following breakout and RS badge visibility across all tabs
- **WHEN** 어떤 기준 탭(`RS`, `거래대금`, `상승`, `하락`, `거래량`, `시가총액`)에서든 랭킹 행이 렌더링된다
- **THEN** `is_all_time_high`인 종목에는 `ATH`, `is_all_time_high`가 아니면서 `is_52w_high`인 종목에는 `52WH` 배지를 표시하고, `rs > 0`인 종목은 RS 점수를 함께 노출하여 유동성/등락 상위 종목의 추세 강도를 즉시 판별할 수 있게 한다

#### Scenario: Mobile 3-column compact layout
- **WHEN** 모바일(`768px` 미만) 뷰포트에서 랭킹 테이블이 렌더링된다
- **THEN** 각 행은 1열(순위 + 종목명 + 시장/RS/신고가 미니 배지), 2열(활성 탭 핵심 지표 1개: `RS`·`상승`·`하락` 탭은 RS 배지, `거래대금` 탭은 거래대금, `거래량` 탭은 거래량, `시가총액` 탭은 시가총액), 3열(현재가 + 등락률)의 3열로 표시된다

#### Scenario: Desktop multi-column layout with active metric highlight
- **WHEN** 데스크톱(`768px` 이상) 뷰포트에서 랭킹 테이블이 렌더링된다
- **THEN** 순위, 종목명(시장·돌파 배지), 현재가, 등락률, RS, 거래대금, 거래량, 시가총액 컬럼을 모두 표시하고 현재 활성 기준 탭에 해당하는 컬럼 헤더와 값을 시각적으로 강조한다
