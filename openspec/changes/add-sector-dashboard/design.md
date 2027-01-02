# Design

## Context

`krx_daily_stock_sectors`에 WICS 10개 대분류 섹터 / 28개 산업군(2,439종목)이 일별 스냅샷으로 적재되어 있습니다. 이제 `/sector` 페이지를 정식 오픈하여 토스증권 스타일의 계층형 트리맵과 네이버증권 스타일의 산업군 랭킹 테이블을 `stockspace`의 HTMX + Alpine.js + DaisyUI v5 아키텍처에 맞게 구현합니다.

## Decisions

### 1. Tinybird Pipe 2종 (`sector_overview`, `sector_stocks`)
- **`sector_overview`**:
  - `krx_daily_stock_sectors` (`date = target_date AND source = 'wics'`)를 `krx_daily_stocks` 및 `krx_daily_adjusted_stocks`와 조인(스팩·비보통주 제외, 선택적 `market_name` 필터).
  - ClickHouse 집계 함수로 28개 산업군별 `stock_count`, `total_marcap`, `total_amount`, `weighted_changes_ratio` (`sum(marcap * changes_ratio) / nullIf(sum(marcap), 0)`), `avg_changes_ratio`, `avg_rs` (`avgIf(rs, rs > 0)`), `rs_80_plus_count`, `new_high_52w_count`, `advancing_count`, `unchanged_count`, `declining_count`, 그리고 `top_stocks` (`arraySlice(arraySort(x -> -x.3, groupArray((name, code, marcap, changes_ratio, rs))), 1, 2)` 또는 JSON 문자열 포맷)를 단일 쿼리로 반환.
- **`sector_stocks`**:
  - 특정 `target_date` + `industry_code` (또는 `sector_code`) + `market_name`에 속한 보통주 전체를 `marcap DESC` 순으로 반환. `stock_drawer.html`이 요구하는 모든 필드(`name`, `code`, `market`, `close`, `changes`, `changes_ratio`, `marcap`, `amount`, `rs`, `rs_1m`~`rs_12m`, `prev_high_52w`, `prev_high_all_time`, `wgt`, `sector_name`, `industry_name`) 포함.

### 2. 외부 라이브러리 없는 경량 Squarified Treemap (`app/static/js/sector_treemap.js`)
- 표준 Bruls-Huizing-van Wijk **Squarified Treemap** 알고리즘을 순수 JS로 구현하여 각 타일의 종횡비가 정사각형에 가깝도록 배치.
- HTML 절대배치 `<div>` 타일로 렌더링 → Tailwind/DaisyUI 폰트·배지·접근성(`role="button"`, `aria-label`, 키보드 Enter/Space)·호버 툴팁·CSS 트랜지션이 자연스럽게 적용됨.
- **데스크톱 (`>= 768px`)**: 10개 섹터를 외부 컨테이너로 먼저 레이아웃한 뒤, 각 섹터 내부 공간에 소속 산업군 타일을 재귀적으로 레이아웃(Nested Treemap).
- **모바일 (`< 768px`)**: 초기에는 10개 섹터 타일만 레이아웃해 넉넉한 터치 영역을 확보하고, 섹터 탭 시 해당 섹터 내 산업군 타일로 줌인.
- **색상 스케일**:
  - `changes_ratio` 모드: 한국 증시 표준 7단계 히트맵 (강한 하락 진한 파랑 `<= -3%` → 보합 중립 슬레이트 → 강한 상승 진한 로즈/레드 `>= +3%`), Light/Dark 테마별 명도·텍스트 대비 최적화.
  - `avg_rs` 모드: RS 강도 6단계 히트맵 (`< 40` 쿨 슬레이트 → `50~59` 뉴트럴 → `60~69` 웜 앰버 → `70~79` 코랄/오렌지 → `>= 80` 딥 로즈/프라이머리).

### 3. 하이퍼미디어 흐름 (HTMX + Alpine.js 경계 준수)
- **서버 데이터 통신은 전적으로 HTMX**:
  - `/sector` 페이지 로드 → `hx-get="/partials/sectors/overview?market=...&date=..."`
  - 시장 탭 또는 기준일 변경 → HTMX로 `#sector-overview-container` 교체
  - 산업군 클릭 → HTMX로 `/partials/sectors/stocks?industry_code=...&market=...&date=...`를 `#sector-drilldown-container`에 로드
- **클라이언트 UI 상태는 Alpine.js**:
  - 트리맵 축 전환(`sizeMetric: 'marcap' | 'amount'`, `colorMetric: 'changes_ratio' | 'avg_rs'`), 모바일 섹터 줌인 상태(`zoomedSectorCode`), 하단 테이블 대분류 필터 칩(`selectedSector`) 및 컬럼 정렬(`sortCol`, `sortOrder`), 툴팁 표시.
