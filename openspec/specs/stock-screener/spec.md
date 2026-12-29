# stock-screener Specification

## Purpose

`종목 > 스크리너`(`/stock/screener`)에서 4가지 추세추종 전략 프리셋과 종목명·코드 검색, 시장, RS, RS 가속, 이동평균 추세(`MA20/60/120/240`), 신고가, 시가총액, 거래대금 조건을 조합하여 매매 후보 종목을 고속 필터링하고 탐색하는 동작을 정의합니다.

## Requirements

### Requirement: Stock Screener Routing, Default Filter State, and Edge Caching
시스템은 `/stock/screener` 페이지 셸과 `/partials/stocks/screener` HTMX 파셜 엔드포인트를 제공해야 하며(SHALL), 쿼리 파라미터 미지정 시 기본 조건으로 `시가총액 2천억 이상`(`marcap=over2000`)과 `전체` 시장(`market=ALL`)을 적용하고, 허용되지 않은 파라미터는 안전하게 기본값으로 정규화하며 차등 엣지 캐싱 헤더를 적용해야 한다(MUST).

#### Scenario: Default screener load with 200B KRW market cap filter
- **WHEN** 사용자가 쿼리 파라미터 없이 `GET /stock/screener`에 접속한다
- **THEN** 페이지 셸은 최신 거래일(`get_latest_rs_date()`)과 `marcap=over2000`, `market=ALL`을 기본 필터 상태로 주입하여 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600` 헤더와 함께 반환하고, HTMX로 `/partials/stocks/screener`를 비동기 로드한다

#### Scenario: Differentiated edge caching for screener partial
- **WHEN** 클라이언트가 `GET /partials/stocks/screener`를 요청한다
- **THEN** `date` 명시 비어 있지 않은 응답에는 `s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에는 `s-maxage=300, stale-while-revalidate=600`, 조건에 맞는 종목이 없는 응답에는 `Cache-Control: no-store` 헤더를 반환하고 `[data-actual-date]`로 기준일 입력기를 동기화한다

### Requirement: Server-Side Multi-Condition Screening Pipe and Indicator Formulas
시스템은 `screen_stocks` Tinybird 파이프를 통해 지정 거래일(`target_date`)의 보통주(스팩 `.*스팩.*`, 비보통주 `.*[579KLMNO]$`, 거래정지 `amount == 0` 제외)를 대상으로 모든 활성 조건의 교집합(AND)을 적용하여 `RS` 내림차순으로 반환해야 한다(SHALL).

#### Scenario: Moving average trend template conditions
- **WHEN** `ma_trend` 필터가 지정된다
- **THEN** 시스템은 각 조건에 대해 0 이하 결측 이동평균을 제외하고 다음 수식을 엄격히 적용한다:
  - `stage2`: `ma240 > 0 AND close > ma60 AND ma60 > ma120 AND ma120 > ma240`
  - `aligned_20_60_120`: `ma120 > 0 AND close > ma20 AND ma20 > ma60 AND ma60 > ma120`
  - `above_ma20`: `ma20 > 0 AND close > ma20`
  - `above_ma60`: `ma60 > 0 AND close > ma60`
  - `above_ma240`: `ma240 > 0 AND close > ma240`

#### Scenario: RS, RS acceleration, moving average rising slope, new high, market cap, trading value, and search filters
- **WHEN** 사용자가 복합 조건을 조합해 조회한다
- **THEN** 시스템은 다음 조건을 교집합으로 평가한다:
  - `min_rs > 0`: `rs >= min_rs`
  - `rs_accel == 1`: `rs_6m > 0 AND rs_1m > rs_3m AND rs_3m > rs_6m`
  - `ma_rising`: 실제 거래일 기준 이전 이동평균과 비교하여 상승 중인 종목을 필터링한다
    - `ma20`: `ma20 > 0 AND prev_ma20_5d > 0 AND ma20 > prev_ma20_5d` (정확히 5거래일 전 대비)
    - `ma60`: `ma60 > 0 AND prev_ma60_5d > 0 AND ma60 > prev_ma60_5d` (정확히 5거래일 전 대비)
    - `ma120`: `ma120 > 0 AND prev_ma120_20d > 0 AND ma120 > prev_ma120_20d` (정확히 20거래일 전 대비)
    - `ma240`: `ma240 > 0 AND prev_ma240_20d > 0 AND ma240 > prev_ma240_20d` (정확히 20거래일 전 대비, 미너비니 공식 기준)
  - `new_high == '52w'`: `(prev_high_52w > 0 AND close > prev_high_52w) OR (prev_high_all_time > 0 AND close > prev_high_all_time)`
  - `new_high == 'ath'`: `prev_high_all_time > 0 AND close > prev_high_all_time`
  - `new_high == 'within_10'`: `prev_high_52w > 0 AND close >= greatest(prev_high_52w, high) * 0.90`
  - `new_high == 'within_25'`: `prev_high_52w > 0 AND close >= greatest(prev_high_52w, high) * 0.75`
  - `from_52w_low`: 수정주가 기준 당일 저가(`adj_low > 0`)를 포함한 52주 저점 대비 상승폭 필터
    - `above_30`: `prev_low_52w > 0 AND adj_close >= least(prev_low_52w, if(adj_low > 0, adj_low, prev_low_52w)) * 1.30` (미너비니 공식 6번 기준)
    - `above_50`: `prev_low_52w > 0 AND adj_close >= least(prev_low_52w, if(adj_low > 0, adj_low, prev_low_52w)) * 1.50`
    - `above_100`: `prev_low_52w > 0 AND adj_close >= least(prev_low_52w, if(adj_low > 0, adj_low, prev_low_52w)) * 2.00`
  - `vol_ratio`: 수정주가 거래량(`adj_volume`) 대비 60일 평균 거래량(`volume_ma60`) 배수 필터
    - `surge_40`: `volume_ma60 > 0 AND adj_volume >= volume_ma60 * 1.4` (오닐 최소 기준 +40%)
    - `surge_50`: `volume_ma60 > 0 AND adj_volume >= volume_ma60 * 1.5` (오닐 표준 기준 +50%)
    - `surge_100`: `volume_ma60 > 0 AND adj_volume >= volume_ma60 * 2.0`
    - `dry_up`: `volume_ma60 > 0 AND adj_volume > 0 AND adj_volume <= volume_ma60 * 0.5` (거래량 건조)
  - `marcap`: `over2000`(`marcap >= 200000000000`), `over10000`(`marcap >= 1000000000000`), `under2000`(`marcap > 0 AND marcap < 200000000000`), `2000to10000`(`marcap >= 200000000000 AND marcap < 1000000000000`)
  - `min_amount_eok > 0`: `amount >= min_amount_eok * 100000000`
  - `search_query`(비어 있지 않은 검색어 `q`): 일반 검색어는 Tinybird에서 `positionCaseInsensitiveUTF8(name, search_query) > 0 OR positionCaseInsensitiveUTF8(code, search_query) > 0`으로 필터링하고, 한글 초성 자모(`ㄱ`~`ㅎ`)가 포함된 검색어는 순수 초성(`ㅅㅅㅈㅈ` → `삼성전자`) 및 혼합 검색(`삼성ㅈㅈ`, `SKㅎㅇ`, IME 입력 중 `삼ㅅ`)을 모두 매칭한다

#### Scenario: Korean Chosung and mixed search matching
- **WHEN** 사용자가 검색창에 `ㅅㅅㅈㅈ`, `삼성ㅈㅈ`, `SKㅎㅇ`, 또는 `ㅇㄹ`을 입력한다
- **THEN** 시스템은 Tinybird 스키마 변경 없이 유니코드 초성 매칭을 수행하여 각각 `삼성전자`, `SK하이닉스`, `안랩` 등 일치하는 종목과 정확한 시장별(`전체`/`코스피`/`코스닥`) 카운트를 반환한다

### Requirement: One-Tap Trend-Following Strategy Presets
시스템은 스크리너 상단에 4개의 추세추종 전략 프리셋 칩을 제공해야 하며(SHALL), 프리셋 클릭 시 해당 전략의 필터 조건을 일괄 세팅하고 서버에서 즉시 재조회해야 한다(MUST).

#### Scenario: Applying each strategy preset
- **WHEN** 사용자가 4개 프리셋 중 하나를 클릭한다
- **THEN** 해당 프리셋이 활성 상태로 강조되고 아래 필터 값이 자동 세팅되어 즉시 조회된다:
  - `미너비니 트렌드`(`minervini`): `min_rs=80`, `ma_trend='stage2'`, `ma_rising='ma240'`, `new_high='within_25'`, `from_52w_low='above_30'`, 나머지 조건 초기화
  - `오닐 주도주 돌파`(`oneil`): `min_rs=80`, `new_high='52w'`, `vol_ratio='surge_50'`, `min_amount=100`, 나머지 조건 초기화
  - `RS 모멘텀 가속`(`rs_accel`): `min_rs=80`, `rs_accel=1`, `ma_trend='above_ma20'`, 나머지 조건 초기화
  - `대형 주도주`(`large_leader`): `marcap='over10000'`, `min_rs=80`, `ma_trend='above_ma60'`, 나머지 조건 초기화

#### Scenario: Modifying a filter after selecting a preset
- **WHEN** 프리셋이 적용된 상태에서 사용자가 개별 필터 조건을 수동 변경하거나 활성 프리셋을 다시 클릭한다
- **THEN** 개별 필터 변경 시 프리셋 강조는 해제되고 커스텀 조건 조합으로 유지되며, 활성 프리셋 재클릭 시 기본 상태(`marcap=over2000`)로 복원된다

#### Scenario: Viewing individual strategy preset help and official sources via Split Pill
- **WHEN** 사용자가 각 프리셋 분할 칩(`[ 전략명 | ? ]`)의 우측 `?` 버튼을 클릭한다
- **THEN** 현재 활성 프리셋 필터 상태는 변경되지 않으며(`@click.stop`), 해당 프리셋 1개 전용 도움말(데스크톱 중앙 모달 / 모바일 `<640px` 바텀시트)이 열려 전략 요약, 적용 필터 기준 체크리스트, 국내 시장 매핑 참고, 공식 출처 외부 링크(`target="_blank" rel="noopener noreferrer"`), 그리고 1-tap `이 프리셋 적용하기` 버튼을 제공하며, 모바일 바텀시트에서는 헤더·드래그 핸들 또는 본문 최상단(`scrollTop <= 0`)에서 아래로 스와이프하여 닫을 수 있다

### Requirement: Responsive Filter UI, Market Tab Counts, URL/Date Sync, and 50-Row Infinite Scroll Table
시스템은 모바일(`<768px`)에서 `검색창 + 가로 스크롤 프리셋 칩 + 상세 필터(N) 토글 패널`, 데스크톱(`768px` 이상)에서 인라인 상세 필터 바와 `전체`/`코스피`/`코스닥` 시장 밑줄 탭(각 시장별 매칭 종목 수 실시간 표기)을 제공해야 하며(SHALL), 필터·기준일 변경 시 URL 쿼리 상태를 동기화하고 결과 테이블을 `<template>` 기반 50건 단위 무한 스크롤 및 컬럼 정렬로 렌더링해야 한다(MUST).

#### Scenario: Mobile collapsible filter panel with active filter count badge
- **WHEN** 모바일(`768px` 미만)에서 `/stock/screener`에 접속한다
- **THEN** 상단에는 검색창, 가로 스크롤 프리셋 칩, 그리고 현재 활성 조건 개수가 표시된 `필터 (N)` 토글 버튼만 컴팩트하게 노출되며, 버튼을 탭하면 상세 필터 패널이 펼쳐진다

#### Scenario: Market underline tabs display ALL, KOSPI, and KOSDAQ match counts
- **WHEN** 스크리닝 결과가 파셜로 스왑된다
- **THEN** 현재 활성 시장 탭과 무관하게 `전체`, `코스피`, `코스닥` 탭 옆에 각각 현재 필터 조건의 매칭 종목 수가 `tabular-nums`로 동기화되어 표시된다

#### Scenario: Date picker change preserves active screener filters
- **WHEN** 사용자가 특정 프리셋 또는 커스텀 조건이 적용된 상태에서 상단 고정 서브 헤더의 기준일을 변경한다
- **THEN** `date_hx_include="#screener-filter-form"`을 통해 현재 모든 활성 필터 파라미터가 유지된 채 해당 거래일의 스크리닝 결과가 갱신된다

#### Scenario: 50-row infinite scroll and client-side column sorting
- **WHEN** 스크리닝 결과가 반환된다
- **THEN** 초기에는 상위 `50`건만 DOM에 마운트되며, 하단 스크롤 시 `50`건 단위로 점진적 추가 렌더링되고, 데스크톱 컬럼 헤더 클릭 시 로드된 매칭 결과 전체가 `window.TableSort`로 재정렬된다
