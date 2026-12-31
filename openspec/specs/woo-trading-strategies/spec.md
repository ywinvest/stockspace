# woo-trading-strategies Specification

## Purpose

한국 주식 시장(KOSPI, KOSDAQ)을 대상으로 바닥권 거래량 돌파(`woo1`), 첫 52주 신고가 추세 추종 및 분할 청산(`woo2`), 시장·섹터 과매도 RSI 모니터링을 자동 수행하고 백테스트 결과와 슬랙 시그널 알림을 생성하는 퀀트 전략 체계를 정의합니다.

## Requirements

### Requirement: Woo1 Short-Term Bottom Volume Breakout Screening and Exit Rules
시스템은 KOSPI 시가총액 상위 100위·ETF/ETN/리츠/선박펀드/스팩·우선주를 제외한 종목 중 바닥권 거래량 급증 및 골든크로스 누적 조건을 모두 충족하는 `woo1` 매수 후보를 선별해 슬랙으로 발송하고, T+1 익절 전용·T+2~T+22 복합 손익절 및 타임스탑 규칙으로 백테스트해야 한다(SHALL).

#### Scenario: Woo1 10-condition entry signal detection
- **WHEN** 대상 종목이 `Close <= 52WeekLow * 1.3`(`365D` 저가 기준 +30% 이내), `Low != 52WeekLow`, `Change > 0`, 장중 고가 전일 종가 대비 `+8%` 이상(`High_Change >= 8`), 양봉(`Close > Open`), 거래량 전일 대비 `3배` 초과(`Volume_Change > 3`), 전일 거래량 증가 `4배` 이하, 최근 `30`봉 내 5-20 골든크로스 `2회` 이상, `Close >= MA20`을 모두 만족한다
- **THEN** 시스템은 해당 종목을 당일 `woo1` 매수 후보로 판정하고 고가 상승률·윗꼬리 비율·거래량 배수에 따른 등급과 함께 슬랙 채널로 전송한다

#### Scenario: Woo1 backtest grace-day take-profit, composite stop-loss, and T+22 time-stop
- **WHEN** `woo1` 백테스트가 매수 종가(`buy_price`) 기준으로 이후 거래일을 시뮬레이션한다
- **THEN** 매수 익일(`T+1`)에는 손절 없이 `+8.2%`(`buy_price * 1.082`) 시가/장중 익절만 허용하고, `T+2`~`T+22` 구간에서는 `+8.2%` 익절 또는 음봉 동반 시가·`MA20`·`-8%` 이탈 복합 손절을 우선순위에 따라 적용하며, 미청산 시 `T+22` 종가에 강제 청산한다

### Requirement: Woo2 First 52-Week High Trend-Following Entry and Single-Position Guard
시스템은 스팩·비보통주를 제외한 시가총액(또는 매수 시점 추정 시가총액) `2,000억 원` 이상 보통주 중 장기 이동평균선 상승 기울기와 첫 52주 신고가 돌파를 만족하는 `woo2` 진입 신호를 포착하되, 동일 종목의 미청산 포지션 보유 중에는 중복 진입을 차단해야 한다(MUST).

#### Scenario: Woo2 first 52-week high breakout entry validation
- **WHEN** 미보유 종목이 전일 미돌파 후 당일 종가로 전일 기준 `364D` 최고가를 첫 초과 돌파(`Close > Pre52WeekHigh > 0`)하고, `MA20`·`MA60`·`MA120`·`MA240` 기울기가 모두 양수이며, `Change < 0.295`(상한가 제외), 당일·전일 `Volume > 0`, 20일선 이격도 `MA20_Gap < 0.35`, 추정 시가총액 `2,000억 원` 이상을 모두 충족한다
- **THEN** 시스템은 당일 종가로 신규 진입을 기록하고 해당 포지션이 전량 청산(`Full_Sell_Date`)되기 전까지 후속 돌파 신호를 무시한다

### Requirement: Woo2 Two-Stage Exit and Market-Adaptive Trailing Stop
시스템은 `woo2` 진입 포지션에 대해 1차 `+24.2%`(3R+수수료) 절반 익절 또는 `-8.0%`(-1R) 전량 손절을 수행하고, 절반 익절된 잔여 물량은 1차 익절일 시장 지수의 5일선 상회 여부에 따라 차등 설정되는 트레일링 스탑·추세 붕괴·대량거래 장대음봉(2단계 고가·양봉·거래량 회복 확인) 조건 중 최초 발생일 종가에 전량 청산해야 한다(SHALL).

#### Scenario: Stage-1 half take-profit vs full stop-loss
- **WHEN** 진입 익일 이후 시가 또는 장중 고가가 `buy_price * 1.242`에 먼저 도달하거나 종가가 `buy_price * 0.92` 미만으로 하락한다
- **THEN** `+24.2%` 도달 시 시가(갭상승 시) 또는 목표가에 절반(`half`)을 1차 익절해 잔여 물량을 2차 청산 단계로 넘기고, `-8.0%` 종가 이탈이 먼저 발생하면 당일 종가에 전량(`full`) 손절 종료한다

#### Scenario: Market-adaptive stage-2 runner exit
- **WHEN** 1차 절반 익절 다음 거래일부터 잔여 물량을 모니터링한다
- **THEN** 1차 익절일 소속 시장 지수가 `Close > MA5`이면 `+8.2%`(`1.082`), `Close <= MA5` 약세이면 `+16.2%`(`1.162`)를 트레일링 스탑 기준가로 설정하고, ① 종가의 트레일링 스탑 하회, ② `Close < MA20` 및 `MA20_Slope < 0` 및 `Close < Highest_22 - 3 * ATR_22` 추세 붕괴, ③ 거래량 급증(`전일*1.2` 또는 `20일평균*1.5` 초과) 동반 `-8%` 초과 장대음봉 발생일(`T`) 이후 `T+1`이 양봉(`Close > Open`)으로 `High[T]`를 초과하면 경고 해제(`T+2`부터 정상 보유), `T+1`이 음봉/도지(`Close <= Open`)면 `T+1` 종가 즉시 청산, `T+1`이 양봉이나 `High[T]` 미돌파 시 `T+2`가 양봉 및 `Close[T+2] > High[T]` 및 `Volume[T+1] + Volume[T+2] > Volume[T]`를 모두 충족하지 못하면 `T+2` 종가 청산 중 최초 발생일 종가에 전량 청산한다

#### Scenario: Woo2 daily Slack buy/sell reports and backtest exports
- **WHEN** `woo2` 일일 스크립트 또는 백테스트가 실행된다
- **THEN** 일일 실행은 최신 거래일 기준 시장 신호 헤더·RS 메달 등급이 포함된 매수 후보 메시지와 당일 1차/2차 매도 후보 메시지를 각각 슬랙으로 전송하며, 백테스트는 거래 이력 CSV와 최신 영업일 보통주 RS 엑셀 파일을 생성한다

### Requirement: Multi-Market Oversold RSI Slack Monitoring
시스템은 한국 및 글로벌 주요 지수·섹터 티커의 최근 6개월 일봉 기준 14일 `RSI`를 오름차순(과매도 순)으로 정렬해 슬랙으로 리포트하고, 한국 시장 실행 시 주요 섹터 ETF의 구성 비중 상위 10개 종목 RSI를 스레드 댓글로 추가 전송해야 한다(SHALL).

#### Scenario: Korea market RSI report with ETF constituent threads
- **WHEN** `--market korea` 옵션으로 RSI 모니터링이 실행된다
- **THEN** 전체 대상 티커를 14일 `RSI` 오름차순으로 메인 슬랙 메시지에 발송하고, 섹터 ETF 티커에 대해서는 현금을 제외한 구성 비중 상위 10개 종목의 `RSI` 오름차순 목록을 해당 메시지의 스레드 응답으로 전송한다
