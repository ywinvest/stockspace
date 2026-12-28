# Tasks: `add-market-ranking`

## 1. Tinybird 분석 파이프 추가 및 등록
- [x] 1.1 `tinybird/pipes/market_ranking_stocks.py` 신설 (`target_date`, `metric`, `market_name`, `limit` 파라미터, 스팩·비보통주 제외, `ANY LEFT JOIN`, 6개 기준별 필터·정렬 규칙 구현)
- [x] 1.2 `tinybird/pipes/__init__.py` 및 `tinybird/client.py`에 `market_ranking_stocks` 파이프 등록
- [x] 1.3 Tinybird 워크스페이스에 `market_ranking_stocks` 파이프 배포 및 6개 기준(`rs`, `amount`, `gainers`, `losers`, `volume`, `marcap`) × 시장(`ALL`, `KOSPI`, `KOSDAQ`) 응답 확인

## 2. Backend CRUD 및 View 라우트 구현
- [x] 2.1 `app/crud/market.py`에 `VALID_RANKING_TABS`, `VALID_RANKING_MARKETS`, `format_volume`, `get_market_ranking_data` 구현 (`compute_breakout_metrics` 및 `build_drawer_payload` 재사용, 잘못된 파라미터 기본값 폴백)
- [x] 2.2 `app/routes/views/market.py`에 `GET /market/ranking` 페이지 셸 라우트 및 `GET /partials/markets/ranking` HTMX 파셜 라우트 추가 (`PAGE_CACHE_HEADERS`, `select_partial_cache_headers` 적용)

## 3. 공통 네비게이션 및 시장 랭킹 템플릿 구현
- [x] 3.1 `app/templates/partials/_domain_subnav.html`에 선택적 `date_hx_include` 지원 추가
- [x] 3.2 `app/templates/partials/market/_subnav.html` 신설(`시장 현황`, `랭킹` 탭) 및 `app/templates/pages/market.html`이 이를 사용하도록 전환
- [x] 3.3 `app/templates/base.html` 데스크톱 Navbar `시장` 항목을 `시장 현황` · `랭킹` 드롭다운으로 확장 (모바일 하단 Dock 2개 유지)
- [x] 3.4 `app/templates/pages/market/ranking.html` 신설 (`stockDrawer()` 래퍼, Sticky 6개 기준 탭 + 3개 시장 밑줄 탭, URL 쿼리 동기화, HTMX 로딩 인디케이터, `partials/stock/stock_drawer.html` 포함)
- [x] 3.5 `app/templates/partials/market/ranking_table.html` 신설 (`[data-actual-date]` 동기화, 데스크톱 8열 활성 컬럼 강조, 모바일 3열 압축 레이아웃, 행 클릭 시 `open-stock-drawer` 이벤트 발송, 빈 상태 처리)

## 4. 검증 및 품질 확인
- [x] 4.1 로컬 FastAPI 서버 실행 후 `/market`, `/market/ranking`, `/partials/markets/ranking` 응답 상태 코드, 캐시 헤더, 잘못된 쿼리 파라미터 폴백 동작 확인
- [x] 4.2 브라우저(데스크톱 + 모바일 뷰포트)에서 6개 기준 탭 전환, 시장 탭 전환, 기준일 변경 시 상태 유지, 행 클릭 시 `Stock Drawer` 오픈/닫기 및 Light/Dark 테마 대비 검증
- [x] 4.3 콘솔 에러 및 HTMX 스왑 오류(`htmx:responseError`) 없음 확인
