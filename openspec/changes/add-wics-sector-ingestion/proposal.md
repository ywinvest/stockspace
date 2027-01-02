# Proposal

## Why

현재 `stockspace`는 시장 지수(`krx_daily_indices`), 원시 시세(`krx_daily_stocks`), 수정주가 및 RS·신고가 지표(`krx_daily_adjusted_stocks`)를 Tinybird(ClickHouse)에 적재하고 있으나, 종목별 **산업/섹터 분류 데이터**가 부재하여 `섹터` 도메인(`/sector`) 구현과 섹터별 상대강도(RS)·신고가 집계 분석을 수행할 수 없습니다.

1. **국내 실무 표준(WICS) 기반 섹터 데이터 적재 필요**: WiseIndex(FnGuide) WICS 체계는 10개 대분류(섹터)와 28개 중분류(산업군)로 국내 상장 종목을 중복 없이(1:1 MECE) 분류하며, 공개 JSON API(`GetIndexComponets`)를 통해 특정 기준일(`dt=YYYYMMDD`) 시점의 실제 구성종목(Point-in-Time)을 조회할 수 있습니다.
2. **시점별(Point-in-Time) 섹터 변화 보존**: 기업의 사업 확장이나 산업 분류 개편으로 과거와 현재의 섹터 소속이 달라질 수 있으므로, 기존 주가 데이터와 동일하게 일자별 스냅샷(`(date, source, code)`)으로 적재하여 과거 시점의 섹터 구성을 왜곡 없이 보존해야 합니다.
3. **Tinybird 단독 아키텍처 유지**: 현재 운영 아키텍처는 Supabase 없이 Tinybird(ClickHouse) 단일 분석 스토어를 사용 중이며, 일일 배치 Append-only 성격의 섹터 데이터 역시 Tinybird에 통합 적재함으로써 운영 복잡도를 최소화하고 기존 주가·RS 테이블과 즉시 조인할 수 있습니다.

## What Changes

- **Tinybird 신규 데이터소스 `krx_daily_stock_sectors` 정의 및 등록**:
  - `tinybird/datasources/krx_daily_stock_sectors.py` 신설 및 `tinybird/datasources/__init__.py`, `tinybird/client.py` 등록.
  - 일자별 종목의 WICS 대분류(`sector_code`, `sector_name`) 및 중분류(`industry_code`, `industry_name`), 산업군 내 시총 비중(`wgt`), 분류 출처(`source='wics'`)를 단일 행으로 저장하는 `MergeTree` 테이블(`toYYYYMM(date)` 파티셔닝)을 정의합니다.
  - 향후 `krics`나 `naver_theme` 등 추가 분류 체계를 스키마 변경 없이 확장할 수 있도록 `source` 컬럼을 정렬 키에 포함합니다.
- **WICS 일일 섹터 수집 스크립트(`scripts/ingest_daily_krx_sectors.py`) 신설**:
  - WiseIndex 공개 JSON 엔드포인트에서 WICS 28개 산업군(10개 대분류 전체 커버)의 기준일 구성종목을 수집합니다.
  - 거래일 검증(`is_trading_date`), 중복 제거, `WICS ` 접두사 정규화, Parquet 변환 후 기존 일자 레코드 선택 삭제(`source = 'wics' AND date = '...'`) 및 멱등 적재(`upload_parquet_to_tinybird`)를 수행합니다.
  - `--date YYYY-MM-DD`(또는 `YYYYMMDD`) 및 `--dry-run` CLI 옵션을 지원합니다.
- **일일 자동화 워크플로우 연동**:
  - `.github/workflows/daily_update.yml`에 WICS 섹터 일일 적재 단계(`ingest_daily_krx_sectors.py`)를 추가합니다.
- **단위 테스트 추가**:
  - `tests/scripts/test_ingest_daily_krx_sectors.py`에서 WICS 응답 파싱, `WICS ` 접두사 제거, 중복 코드 제거, 빈 응답 방어, 멱등 적재 분기(`--dry-run` 포함)를 검증합니다.
- **Non-Goals (범위 외)**:
  - 네이버 금융 테마(N:M 다중 소속) 및 KRICS 수집은 이번 변경에서 제외합니다(후속 변경으로 분리).
  - `/sector` 웹 페이지 UI, HTMX 파셜, FastAPI 라우트·CRUD 및 섹터 집계용 Tinybird Pipe 구현은 이번 변경에서 제외합니다.
  - Supabase PostgreSQL 테이블(`app/models.py`) 추가는 수행하지 않습니다.

## Capabilities

### New Capabilities
- 없음 (기존 데이터 파이프라인 계약 확장)

### Modified Capabilities
- `krx-data-and-indicators`: WICS 기준 일별 종목-섹터/산업군 매핑 데이터소스(`krx_daily_stock_sectors`) 스키마 및 멱등 일일 수집·적재 계약 추가

## Impact

- **영향받는 시스템 레이어**:
  - **`tinybird/`**: `tinybird/datasources/krx_daily_stock_sectors.py` 신설, `tinybird/datasources/__init__.py` 및 `tinybird/client.py` 수정.
  - **`scripts/`**: `scripts/ingest_daily_krx_sectors.py` 신설.
  - **`.github/workflows/`**: `.github/workflows/daily_update.yml`에 섹터 적재 스텝 추가.
  - **`tests/`**: `tests/scripts/test_ingest_daily_krx_sectors.py` 신설.
  - **`app/models.py`, `app/crud/`, `app/routes/`, `app/templates/`**: 변경 없음.
