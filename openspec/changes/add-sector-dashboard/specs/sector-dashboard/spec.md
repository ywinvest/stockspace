## ADDED Requirements

### Requirement: WICS Sector and Industry Group Overview Pipe and KPI Summary
시스템은 Tinybird `sector_overview` 파이프를 통해 특정 거래일(`target_date`) 및 시장(`ALL`, `KOSPI`, `KOSDAQ`)의 WICS 28개 산업군(10개 대분류 섹터 포함)에 대해 보통주(스팩·비보통주 제외) 기준 `stock_count`, `total_marcap`, `total_amount`, `weighted_changes_ratio`(시총가중 등락률), `avg_changes_ratio`, `avg_rs`, `rs_80_plus_count`, `new_high_52w_count`, `advancing_count`, `unchanged_count`, `declining_count`, 대표 주도주 `top_stocks`를 집계하여 반환해야 한다(SHALL).

#### Scenario: Market-cap weighted return and RS aggregation per industry group
- **WHEN** `target_date`에 WICS 섹터 데이터와 주가 데이터가 모두 존재하는 거래일을 조회한다
- **THEN** 각 산업군의 `weighted_changes_ratio`는 `sum(marcap * changes_ratio) / sum(marcap)`으로, `avg_rs`는 `rs > 0`인 종목들의 평균 RS로, `new_high_52w_count`는 `amount > 0 AND prev_high_52w > 0 AND close > prev_high_52w` 조건을 만족하는 종목 수로 정확히 산출된다

#### Scenario: Missing date unified empty state on sector overview
- **WHEN** 사용자가 주말·공휴일 또는 섹터 데이터 미적재 일자를 `/partials/sectors/overview?date=...`로 조회한다
- **THEN** 시스템은 `data-no-data-date-state="true"` 공통 빈 상태 카드(`partials/_no_data_date.html`)와 최근 적재일 이동 버튼을 반환하며 `Cache-Control: no-store` 헤더를 사용한다

### Requirement: Interactive Hierarchical Squarified Treemap with Dual-Axis Controls
시스템은 `/sector` 대시보드에서 외부 차트 라이브러리 없이 경량 Squarified Treemap을 렌더링하고, 타일 크기(`marcap` 시가총액 | `amount` 거래대금)와 타일 색상(`changes_ratio` 등락률 | `avg_rs` 평균 RS)을 클라이언트에서 즉시 전환할 수 있어야 한다(SHALL).

#### Scenario: Desktop nested sector-to-industry treemap
- **WHEN** 데스크톱(`768px` 이상)에서 `/sector`를 조회한다
- **THEN** 10개 WICS 대분류 섹터 프레임 안에 28개 산업군 타일이 선택된 크기 축 비례로 중첩 배치되며, 선택된 색상 축(등락률 7단계 빨강↔파랑 또는 평균 RS 강도 스케일)에 따라 Light/Dark 테마 대비를 유지하며 렌더링된다

#### Scenario: Mobile 2-step touch-friendly treemap drilldown
- **WHEN** 모바일(`768px` 미만)에서 `/sector`를 조회한다
- **THEN** 초기 트리맵은 10개 WICS 대분류 섹터 타일을 큼직하게 표시하고, 사용자가 특정 섹터 타일을 탭하면 해당 섹터 산하 산업군 타일로 줌인되며 브레드크럼(`전체 > {섹터명}`)으로 상위 복귀할 수 있다

### Requirement: Industry Group Ranking Table and Constituent Stock Drilldown
시스템은 트리맵 하단에 28개 산업군 상세 랭킹 테이블(대분류 필터 칩 + Alpine.js 즉시 정렬)을 제공하고, 트리맵 타일 또는 테이블 행에서 특정 산업군을 선택하면 `/partials/sectors/stocks`를 통해 소속 종목 트리맵과 종목 리스트를 HTMX로 로드하며, 개별 종목 클릭 시 기존 공통 상세 드로어(`stock_drawer.html`)를 오픈해야 한다(SHALL).

#### Scenario: Clicking an industry group loads constituent stocks and opens stock drawer
- **WHEN** 사용자가 트리맵 타일 또는 랭킹 테이블에서 `반도체와반도체장비`(`G4530`)를 클릭한다
- **THEN** `/partials/sectors/stocks?date=...&industry_group_code=G4530&market=...` 파셜이 로드되어 브레드크럼(`전체 > IT > 반도체와반도체장비`), 소속 상위 종목 트리맵 및 전체 종목 리스트가 표시되고, 종목 클릭 시 `open-stock-drawer` 이벤트로 공통 상세 드로어가 열린다
