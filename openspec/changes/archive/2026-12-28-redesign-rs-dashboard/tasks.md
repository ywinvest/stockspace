# Tasks: `redesign-rs-dashboard`

## 1. Tinybird 분석 파이프 추가 및 배포
- [x] 1.1 `tinybird/pipes/rs_leader_stocks.py` 신설 (`target_date`, `min_rs=80.0`, 스팩·비보통주·거래정지 제외, RS 내림차순 정렬)
- [x] 1.2 `tinybird/pipes/__init__.py` 및 `tinybird/client.py`에 `rs_leader_stocks` 등록
- [x] 1.3 Tinybird 워크스페이스에 `rs_leader_stocks` 파이프 배포 및 실제 데이터(`RS 80+`, `RS 가속`) 응답 검증

## 2. Backend CRUD 및 View 라우트 리팩토링
- [x] 2.1 `app/crud/stock/rs.py` 리팩토링: `enrich_rs_leader_row` (`is_rs_accelerating`, `build_drawer_payload`, `marcap_formatted`, `amount_formatted`), `build_rs_dashboard_context` (`rs_accel_pct`), `get_rs_dashboard_data` 구현
- [x] 2.2 `app/routes/views/stock/rs.py` 업데이트: `/partials/stocks/rs`가 `get_rs_dashboard_data`를 호출하여 `partials/stock/rs_content.html`을 렌더링하도록 전환

## 3. 템플릿 개편 및 네비게이션 라벨 통일
- [x] 3.1 `app/templates/base.html` 및 `app/templates/partials/stock/_subnav.html`에서 `RS 랭킹` 라벨을 `RS`로 간결화
- [x] 3.2 `app/templates/pages/stock/rs.html` 개편: `new_highs.html`과 동일한 2단 대시보드 셸 + `rsDashboard` Alpine 컴포넌트(KPI/시장/거래대금/시총 필터, `rsViewMode` `table`/`card` 전환, `window.TableSort` 정렬) 구현
- [x] 3.3 `app/templates/partials/stock/rs_content.html` 신설 (1단 컴팩트 RS 요약 카드 + 2단 아이콘 전용 테이블/카드 전환 리스트 + `Stock Drawer` 연동) 및 미사용 `app/templates/partials/stock/rs_table.html` 제거

## 4. 검증 및 품질 확인
- [x] 4.1 로컬 FastAPI 서버에서 `/stock/rs`, `/partials/stocks/rs`, `/rs`, `/stock` 응답 상태 코드, 캐시 헤더, 과거 거래일 조회 확인
- [x] 4.2 브라우저(데스크톱 + 모바일)에서 `RS 80+`/`RS 가속` KPI 타일 토글, 3종 분포 막대 필터링·초기화, 테이블/카드 전환, 컬럼 정렬, `Stock Drawer` 오픈/닫기 및 Light/Dark 테마 대비 검증
- [x] 4.3 콘솔 에러 및 HTMX 스왑 오류 없음 확인
