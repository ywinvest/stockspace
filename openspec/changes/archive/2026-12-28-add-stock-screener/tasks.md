# Tasks: `add-stock-screener`

## 1. Tinybird 분석 파이프 추가 및 배포
- [x] 1.1 `tinybird/pipes/screen_stocks.py` 신설 (`target_date`, `q`, `market_name`, `min_rs`, `rs_accel`, `ma_trend`, `new_high`, `marcap_bucket`, `min_amount_eok`, `limit` 파라미터 및 복합 필터 SQL 구현)
- [x] 1.2 `tinybird/pipes/__init__.py` 및 `tinybird/client.py`에 `screen_stocks` 등록
- [x] 1.3 Tinybird 워크스페이스에 `screen_stocks` 파이프 배포 및 기본(`over2000`)·4개 전략 프리셋 응답 확인

## 2. Backend CRUD 및 View 라우트 구현
- [x] 2.1 `app/crud/stock/screener.py` 신설: `SCREENER_PRESETS`, 필터 정규화(`normalize_screener_params`), `get_screener_data` (`is_rs_accelerating`, `is_stage2`, `compute_breakout_metrics`, `build_drawer_payload` 포함) 구현
- [x] 2.2 `app/routes/views/stock/screener.py` 신설 (`GET /stock/screener`, `GET /partials/stocks/screener`, 차등 엣지 캐싱) 및 `app/routes/views/stock/__init__.py`에 라우터 등록

## 3. 네비게이션 확장 및 스크리너 템플릿 구현
- [x] 3.1 `app/templates/partials/stock/_subnav.html` 및 `app/templates/base.html` `종목` 드롭다운에 `스크리너`(`/stock/screener`) 추가
- [x] 3.2 `app/templates/pages/stock/screener.html` 신설 (검색창, 4개 원클릭 전략 프리셋 칩, 모바일 `상세 필터 (N)` 토글 패널 / 데스크톱 인라인 필터 바, 시장 밑줄 탭, `date_hx_include="#screener-filter-form"`, URL 동기화, `Stock Drawer` 포함)
- [x] 3.3 `app/templates/partials/stock/screener_table.html` 신설 (`[data-actual-date]`, `<script id="screener-drawer-payloads">`, `<template>` 50건 단위 무한 스크롤, `window.TableSort` 정렬, 모바일 3열 / 데스크톱 10열, `가속`·`정배열`·`ATH`·`52WH` 배지, 빈 상태 처리)

## 4. 검증 및 품질 확인
- [x] 4.1 로컬 FastAPI 서버에서 `/stock/screener`, `/partials/stocks/screener` 기본 상태, 4개 프리셋, 검색어, 잘못된 파라미터 폴백 및 캐시 헤더 확인
- [x] 4.2 브라우저(데스크톱 + 모바일)에서 4개 프리셋 클릭, 모바일 상세 필터(N) 토글, 검색어 디바운스, 50건 무한 스크롤, 컬럼 정렬, `Stock Drawer` 오픈/닫기, Light/Dark 테마 대비 및 콘솔 에러 없음 검증
