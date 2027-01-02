## ADDED Requirements

### Requirement: Daily WICS Stock Sector Classification Ingestion and Storage
시스템은 거래일마다 WiseIndex WICS 28개 산업군(10개 대분류 섹터 전체 포함)의 기준일(`dt=YYYYMMDD`) 구성종목을 수집하여 `krx_daily_stock_sectors` Tinybird 데이터소스에 `source='wics'` 기준의 일별 스냅샷으로 멱등 적재해야 한다(SHALL).

#### Scenario: Complete 28 industry group fetch and 3-level normalization
- **WHEN** 유효한 거래일 `target_date`에 대해 WICS 섹터 수집이 실행된다
- **THEN** 시스템은 10개 대분류(`G10`~`G55`) 산하 28개 산업군 코드를 모두 조회하고, `IDX_NM_KOR`의 `"WICS "` 접두사를 제거하여 `industry_group_name`으로 정규화하며, 네이버 금융 업종 API(`m.stock.naver.com/api/stocks/industry`)에서 WICS 3단계 산업/업종(`industry_code`, `industry_name`)을 매핑하고 `code` 기준 중복을 제거한 뒤 `(date, code, name, source, sector_code, sector_name, industry_group_code, industry_group_name, industry_code, industry_name, wgt)` 스키마로 변환한다

#### Scenario: Idempotent daily ingestion scoped by date and source
- **WHEN** `target_date`에 대해 `krx_daily_stock_sectors`에 `source = 'wics'` 레코드가 이미 존재하고 `--dry-run`이 아니다
- **THEN** 시스템은 `date = '{target_date}' AND source = 'wics'` 조건으로 기존 WICS 레코드만 선택 삭제한 뒤 최신 Parquet 스냅샷을 Append 적재한다

#### Scenario: Non-trading day skip and empty-source safeguard
- **WHEN** 주말 또는 KRX 휴장일에 WICS 일일 수집이 실행되거나, 거래일 조회 결과가 비어 있다(0건)
- **THEN** 비거래일인 경우 거래일 검증 단계에서 즉시 종료하여 기존 데이터를 보존하며, 거래일임에도 수집 결과가 0건인 경우 기존 레코드를 삭제하지 않고 비정상 종료해야 한다(MUST)
