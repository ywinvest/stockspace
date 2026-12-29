# krx-data-and-indicators Specification

## Purpose

KRX 시장 지수(KOSPI·KOSDAQ), 원시 주가·시가총액, 수정주가 시계열을 일일·벌크·백필 파이프라인으로 수집하여 Tinybird에 적재하고, 상대강도(RS)·이동평균선·전일 기준 52주 및 역사적 신고가 지표를 일관된 수식과 예외 규칙으로 산출·제공하는 데이터 계약을 정의합니다.

## Requirements

### Requirement: Market Index Indicator Calculation and Storage
시스템은 영업일마다 KOSPI와 KOSDAQ 지수 일봉 시계열에서 단순이동평균(`ma5`, `ma20`, `ma60`, `ma120`), 14일 `rsi`, 14일 EMA 기반 `adx` 및 방향성 지표(`di`: `+DI > -DI`이면 `1`, 아니면 `0`)를 산출하여 `krx_daily_indices`에 멱등 적재해야 한다(SHALL).

#### Scenario: Idempotent daily index ingestion on trading days
- **WHEN** 영업일에 지수 일일 수집이 실행되고 해당 `target_date` 레코드가 이미 존재한다
- **THEN** 시스템은 충분한 워밍업 구간으로 지표를 계산한 뒤 기존 `target_date` 레코드를 삭제하고 최신 지수 행으로 교체 적재한다

#### Scenario: Non-trading day ingestion skip
- **WHEN** 주말 또는 KRX 휴장일에 일일 수집이나 괴리 백필 작업이 실행된다
- **THEN** 시스템은 거래일 검증 단계에서 적재를 즉시 건너뛰고 기존 데이터를 보존한다

### Requirement: Cross-Sectional Relative Strength Calculation
시스템은 `KONEX`를 제외한 KRX 종목의 수정주가 종가 기준 기간별 수익률(`21`, `63`, `126`, `252` 거래일 → `1M`, `3M`, `6M`, `12M`)과 가중 합산 점수(`3M*0.5 + 6M*0.3 + 12M*0.2`)를 일자별 횡단면 백분위(`1`~`99`, 이력 미달 시 `0`)로 변환해 `rs_1m`, `rs_3m`, `rs_6m`, `rs_12m`, `rs`를 산출해야 한다(SHALL).

#### Scenario: Weighted composite RS percentile ranking
- **WHEN** 상장 후 `252` 거래일 이상 경과한 종목들의 특정 거래일 수정주가가 집계된다
- **THEN** `Return_3M * 0.5 + Return_6M * 0.3 + Return_12M * 0.2`(`1M` 제외)의 일자별 백분위 순위를 `round(pct_rank * 98 + 1)`로 환산하여 `1`~`99` 범위의 `rs`를 산출한다

#### Scenario: Insufficient trading history fallback for new listings
- **WHEN** 종목의 상장 후 거래일 수가 특정 기간(`21`/`63`/`126`/`252`봉)에 미달하여 수익률이 결측(`NaN`)된다
- **THEN** 해당 미달 기간의 RS 및 `252`봉이 필요한 통합 `rs`는 `0`으로 저장되고 충족된 단기 기간 RS만 `1`~`99` 값을 갖는다

### Requirement: Moving Averages and Prior-Day Reference Highs and Lows
시스템은 종목별 상장 이래 전체 수정주가 이력을 조회하여 종가 단순이동평균(`ma5`, `ma10`, `ma20`, `ma60`, `ma120`, `ma240`), 거래량 단순이동평균(`volume_ma5`, `volume_ma10`, `volume_ma20`, `volume_ma60`, `volume_ma120`, `volume_ma240`), 전일 고가(`High.shift(1)`) 기준 달력 `364D` 최고가(`prev_high_52w`) 및 누적 최고가(`prev_high_all_time`), 그리고 전일 양수 저가(`Low.where(Low > 0).shift(1)`) 기준 달력 `364D` 최저가(`prev_low_52w`) 및 누적 최저가(`prev_low_all_time`)를 계산해야 한다(SHALL).

#### Scenario: Volume moving averages calculation
- **WHEN** 종목의 수정주가 시계열에서 거래량 이동평균을 산출한다
- **THEN** 각 주기(`5`, `10`, `20`, `60`, `120`, `240`)에 대해 `Volume.rolling(w).mean().round()`를 계산해 `Int64` 정수(`volume_ma5`~`volume_ma240`)로 저장하며, 상장 후 거래일 수가 `w`봉에 미달하는 결측 구간은 `0`으로 저장한다

#### Scenario: Prior-day high and low baselines excluding intraday wicks and zero-low halts
- **WHEN** 종목의 수정주가 시계열에서 기준 최고가·최저가를 산출한다
- **THEN** 당일 고가를 제외한 `High.shift(1)`에 대해 `rolling(window="364D", min_periods=1).max()`로 `prev_high_52w`를, `cummax()`로 `prev_high_all_time`을 계산하고, 거래정지일(`Low <= 0`)을 제외한 `Low.where(Low > 0).shift(1)`에 대해 `rolling(window="364D", min_periods=1).min()`으로 `prev_low_52w`를, `cummin().ffill()`로 `prev_low_all_time`을 정수(`int32`)로 계산하며 상장 첫날 결측값은 `0`으로 저장한다

### Requirement: Breakout Flag and High-Distance Derivation
시스템은 조회 시점에 당일 거래대금(`amount > 0`), 기준 최고가 양수 여부(`prev_high_* > 0`), 당일 종가의 엄격한 초과 돌파(`close > prev_high_*`)를 모두 만족할 때만 신고가 플래그(`is_52w_high`, `is_all_time_high`)를 참으로 판정하고 괴리율(%)을 계산해야 한다(MUST).

#### Scenario: Genuine closing breakout vs equal high or trading halt
- **WHEN** 당일 `amount > 0`이고 `prev_high_52w > 0`인 종목의 종가를 평가한다
- **THEN** `close > prev_high_52w`일 때만 `is_52w_high`를 참으로 판정하며, `close == prev_high_52w`이거나 거래정지(`amount == 0`) 상태이면 거짓으로 판정한다

#### Scenario: Analytical stock query exclusion of SPACs and non-common shares
- **WHEN** 웹 대시보드용 파이프(`all_rs_stocks`, `top_rs_stocks`)가 특정 일자 종목을 조회한다
- **THEN** 종목명에 `스팩`이 포함되거나 종목코드 끝자리가 `5, 7, 9, K, L, M, N, O`인 비보통주를 제외하고 `rs`, `rs_1m`, `rs_3m`, `rs_6m`, `rs_12m` 내림차순으로 반환한다

### Requirement: Corporate Action Discrepancy Backfill and Bulk Safeguards
시스템은 권리락·액면분할·감자 등으로 수정주가 괴리가 발생한 종목의 과거 수정주가 및 최고가를 기존 RS 점수를 보존한 채 재적재하고, 벌크 재적재 시 원천 데이터 유효성 확인 전까지 기존 테이블 Truncate를 차단해야 한다(MUST).

#### Scenario: Automatic adjusted-price discrepancy detection and RS-preserving backfill
- **WHEN** 직전 종가 대비 `|close - prev_close * (1 + change)| / prev_close > 0.05` 이거나 `|change| > 0.35`인 종목이 탐지된다
- **THEN** 해당 종목의 기존 일자별 RS 점수 5종을 백업한 뒤 전체 수정주가 이력으로 이동평균과 최고가를 재계산하고 순차 배치 삭제 및 청크 업로드로 복원한다

#### Scenario: Bulk stock reload empty-source safeguard
- **WHEN** 전체 기간 원시 주가 벌크 적재 실행 시 첫 연도 원천 데이터가 비어 있거나 다운로드에 실패한다
- **THEN** 시스템은 데이터소스 Truncate를 실행하지 않고 즉시 비정상 종료하여 기존 운영 데이터를 보호한다
