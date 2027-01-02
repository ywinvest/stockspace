# Tasks

## 1. Tinybird 파이프 구현 및 배포
- [x] `tinybird/pipes/sector_overview.py` 구현 (28개 WICS 산업군 집계 + 대표 주도주 Top 2)
- [x] `tinybird/pipes/sector_stocks.py` 구현 (산업군/섹터 소속 종목 리스트 + `stock_drawer` 호환 필드)
- [x] `tinybird/pipes/__init__.py` 및 `tinybird/client.py`에 파이프 2종 등록 후 Tinybird Cloud 배포 및 실쿼리 검증

## 2. FastAPI CRUD · 라우트 · 글로벌 내비게이션 연동
- [x] `app/crud/sector.py` 구현 (파라미터 정규화, 최신 섹터 적재일 조회, KPI 3종 산출, 섹터/산업군 집계 및 종목 드로어 포맷팅)
- [x] `app/routes/views/sector.py` 구현 (`/sector`, `/partials/sectors/overview`, `/partials/sectors/stocks`)
- [x] `app/routes/views/__init__.py`, `coming_soon.py`, `shells.py`, `app/deps.py` 업데이트 (`sector` 정식 오픈 + `MENU_BADGES["sector"] = "N"`)
- [x] `app/templates/base.html` 및 `app/static/js/mobile_pager.js` 업데이트 (`Soon` 제거, 기준일 선택기 및 `?date=` 연동 활성화)

## 3. Squarified Treemap JS 및 템플릿 구현
- [x] `app/static/js/sector_treemap.js` 구현 (Squarified 레이아웃, 데스크톱 중첩/모바일 2단 드릴다운, 크기·색상 축 전환, 호버 툴팁, `ResizeObserver`)
- [x] `app/templates/pages/sector.html`, `app/templates/partials/shells/sector.html` 구현
- [x] `app/templates/partials/sector/overview.html` 구현 (KPI 3카드 + 인터랙티브 트리맵 + 28개 산업군 랭킹 테이블)
- [x] `app/templates/partials/sector/stocks_panel.html` 구현 (드릴다운 종목 트리맵 + 종목 리스트 + `open-stock-drawer` 연동)

## 4. 테스트 및 실화면 검증
- [x] `tests/crud/test_sector.py`, `tests/routes/test_sector.py` 작성 및 `test_api_and_misc.py`, `test_no_data_date_state.py` 업데이트
- [x] `.venv/bin/python -m pytest` 전체 통과 확인
- [x] 로컬 서버 실행 후 데스크톱/모바일 뷰포트, Light/Dark 테마, 트리맵 축 전환, 산업군 드릴다운 및 종목 드로어 동작 직접 검증
