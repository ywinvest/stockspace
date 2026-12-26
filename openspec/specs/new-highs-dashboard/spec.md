# new-highs-dashboard Specification

## Purpose

당일 52주 신고가(`52WH`) 및 역사적 신고가(`ATH`) 돌파 종목과 최근 20거래일 시장 신고가 브레드스 추이를 2단 구조(통합 20거래일 브레드스·분포 필터 카드 → 카드/테이블 전환 종목 리스트)로 조회·필터링하는 신고가 전용 대시보드(`/stock/new-highs`) 동작 계약을 정의합니다.

## Requirements

### Requirement: New-Highs Dashboard Routing, Lazy Loading, and Edge Caching
시스템은 `/stock/new-highs` 페이지 셸과 `/partials/stocks/new-highs` HTMX 파셜 엔드포인트(`include_in_schema=False`)를 제공하고, `date` 쿼리 파라미터와 차등 `Cache-Control` 헤더를 지원해야 한다(SHALL).

#### Scenario: Initial page shell and HTMX partial load with latest trading date
- **WHEN** 사용자가 `date` 쿼리 없이 `/stock/new-highs`에 접속한다
- **THEN** 페이지 셸은 최신 거래일을 `date`로 주입하고 `Cache-Control: public, s-maxage=300, stale-while-revalidate=600`을 반환하며, 마운트 시 `GET /partials/stocks/new-highs?date=<resolved_date>`를 비동기 호출하여 2단 대시보드 콘텐츠를 스왑하고 `[data-actual-date]` 값으로 서브 헤더 날짜 선택기를 동기화한다

#### Scenario: Differentiated partial caching for dated, latest, and empty responses
- **WHEN** `/partials/stocks/new-highs`가 Tinybird 조회 결과를 반환한다
- **THEN** `date`가 명시된 비어 있지 않은 응답에는 `Cache-Control: public, s-maxage=43200, stale-while-revalidate=86400`, `date` 미지정 최신 응답에는 `s-maxage=300, stale-while-revalidate=600`, 대상일 데이터가 비어 있는 응답에는 `Cache-Control: no-store` 헤더를 설정한다

### Requirement: Strict Breakout Classification and High-Distance Derivation
시스템은 스팩(`.*스팩.*`) 및 비보통주(`.*[579KLMNO]$`)를 제외한 종목에 대해 거래정지(`amount == 0`) 및 기준 최고가 누락(`<= 0`)을 방어하면서 엄격한 초과 돌파(`close > prev_high_*`) 종목만 추출하고 직전 최고가 대비 돌파율(%)을 산출해야 한다(MUST).

#### Scenario: Strict closing breakout vs equal high or trading halt
- **WHEN** 특정 `target_date`의 종목 종가(`close`), 거래대금(`amount`), 전일 기준 최고가(`prev_high_52w`, `prev_high_all_time`)를 평가한다
- **THEN** `amount > 0`이고 기준 최고가가 `0` 초과일 때 `close > prev_high_52w`이면 `is_52w_high`를, `close > prev_high_all_time`이면 `is_all_time_high`를 참으로 판정하며, `close == prev_high_*` 또는 `amount == 0`인 종목은 제외한다

#### Scenario: Breakout percentage calculation against prior reference high
- **WHEN** `prev_high_52w > 0` 또는 `prev_high_all_time > 0`인 돌파 종목의 돌파율을 산출한다
- **THEN** `pct_from_52w_high = ((close - prev_high_52w) / prev_high_52w) * 100.0` 및 `pct_from_all_time_high = ((close - prev_high_all_time) / prev_high_all_time) * 100.0`으로 계산한다

### Requirement: Layer 1 Unified 20-Day Breadth Card with Large KPI Tiles, 20-Day Average Line, and 3 Distribution Bars
시스템은 1단 영역의 단일 카드 안에 클릭 가능한 대형 KPI 타일(`52주 신고가` Amber / `역사적 신고가` Rose), 동적 20거래일 평균 가로 점선(`평균 N`)과 하단 외부 3지점(`시작 · 중간 · 종료`) 날짜 라벨이 포함된 `최근 20거래일 추이` 순수 SVG 막대 차트(`fill="currentColor"` 기반 Light/Dark 테마 대응), 그리고 3종의 클릭 가능한 구간별 가로 분포 막대(`시장` DaisyUI `info`/`secondary` · `거래대금` Emerald 3단계 · `시가총액` Indigo 3단계)를 통합 제공해야 한다(SHALL).

#### Scenario: Synchronized chart, 20-day average line, and stock list filtering for type and market
- **WHEN** 사용자가 대형 KPI 타일(`52주 신고가`/`역사적 신고가`) 또는 `시장` 가로 분포 막대(`KOSPI`/`KOSDAQ`)를 클릭한다
- **THEN** 최근 `20`거래일 SVG 막대 높이, 20거래일 평균 점선(`평균 N`), 그리고 2단 종목 리스트가 서버 재요청 없이 동시에 필터링된다

#### Scenario: Interactive horizontal distribution bar filtering for trading value and market cap
- **WHEN** 사용자가 `거래대금`(`~100억`, `~500억`, `500억+`) 또는 `시가총액`(`~2천억`, `~1조`, `1조+`) 가로 분포 막대의 특정 구간을 클릭한다
- **THEN** 해당 구간 종목만 즉시 필터링되고 `필터 초기화` 버튼 및 `표시 N 종목` 상태 바가 노출된다

### Requirement: Layer 2 Server-Rendered New-High Stock List with Icon-Only Card/Table View Toggle
시스템은 2단 영역 우측 상단에 텍스트 없는 아이콘 전용 `카드` / `테이블` 보기 전환 버튼을 제공하고(`localStorage` 유지, 기본값 `카드`), 카드 뷰에서는 한글 배지(`역사적신고가` > `52주신고가`)와 4열 핵심 지표 그리드를, 테이블 뷰에서는 `/stock/rs`와 통일된 스타일(`ATH` > `52WH` 배지, `+`/`-` 부호 등락률, RS 아웃라인 배지, 데스크톱 9개 정렬 가능 컬럼 및 모바일 `<768px` 테이블 헤더 숨김 + `종목명`·`현재가/등락률(2줄 스택)`·`RS` 3컬럼)을 표시해야 한다(SHALL).

#### Scenario: Switching between card grid and sortable RS-styled table view with active filters preserved
- **WHEN** 사용자가 종목 섹션 우측 상단의 카드 또는 테이블 아이콘 버튼을 클릭하거나 테이블 뷰에서 컬럼 헤더 정렬을 클릭한다
- **THEN** 서버 재요청 없이 현재 활성화된 필터 상태가 유지된 채 카드 그리드와 정렬 가능한 테이블 뷰 간 즉시 전환되고, 어느 뷰에서든 종목 클릭 시 공통 상세 드로어(`stock_drawer.html`)가 열린다
