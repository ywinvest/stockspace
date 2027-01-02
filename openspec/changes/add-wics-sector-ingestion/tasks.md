# Tasks

## 1. Tinybird Datasource 정의 및 배포
- [x] `tinybird/datasources/krx_daily_stock_sectors.py` 정의 (`MergeTree`, `toYYYYMM(date)`, `sorting_key: ["date", "source", "sector_code", "industry_code", "code"]`)
- [x] `tinybird/datasources/__init__.py` 및 `tinybird/client.py`에 `krx_daily_stock_sectors` 등록
- [x] Tinybird에 `krx_daily_stock_sectors` 데이터소스 배포 및 생성 확인

## 2. WICS 일일 수집 스크립트 및 워크플로우 구현
- [x] `scripts/ingest_daily_krx_sectors.py` 구현 (28개 WICS 산업군 조회, `"WICS "` 접두사 정규화, 중복 제거, 멱등 삭제 및 Parquet 적재, `--date` / `--dry-run` 옵션)
- [x] `.github/workflows/daily_update.yml`에 `ingest_daily_krx_sectors.py` 실행 단계 추가

## 3. 단위 테스트 및 실데이터 적재 검증
- [x] `tests/scripts/test_ingest_daily_krx_sectors.py` 단위 테스트 작성 (파싱, 정규화, 중복 제거, 빈 응답 방어, `--dry-run` 및 멱등 삭제 분기)
- [x] `.venv/bin/pytest tests/scripts/test_ingest_daily_krx_sectors.py` 실행 및 전체 통과 확인
- [x] `scripts/ingest_daily_krx_sectors.py --date 2026-12-30 --dry-run` 실행 확인
- [x] `scripts/ingest_daily_krx_sectors.py --date 2026-12-30` 실제 Tinybird 적재 실행 및 SQL 쿼리로 적재 건수·10개 섹터/28개 산업군 분포 검증
