# Proposal

## Why

`시장 > 랭킹`(`/market/ranking`) 신설로 전체 시장 스냅샷 역할이 분리되었고, 향후 `종목 > 필터` 스크리너가 범용 검색·조건 필터 역할을 전담할 예정입니다. 현재 `/stock/rs`는 전 종목(약 2,400개) 검색창과 패싯 필터 툴바에 초점이 맞춰져 있어, `종목 > 신고가`(`/stock/new-highs`)처럼 **상대강도(RS) 기반 주도주 선별과 모멘텀 가속 포착**에 집중하는 전용 대시보드 경험이 부족합니다.

1. **신선한 주도주(`RS 가속`) 선별 및 시장 로테이션 파악**: 종합 `RS 80+` 종목 중 최근 단기 모멘텀이 가속 중인 **`RS 가속`(`rs_1m > rs_3m > rs_6m`, `rs_6m > 0`)** 종목과 `KOSPI`/`KOSDAQ` 비중·거래대금·시가총액 분포를 한눈에 파악할 수 없습니다.
2. **`종목 > 신고가`와의 UI/UX 일관성 및 이론적 정합성 확보**: `RS`는 횡단면 백분위 순위이므로 일별 종목 수 시계열(20일 막대 차트)은 시장 브레드스 정보량이 낮아 제외하고, 대신 **컴팩트한 1단 요약 카드(KPI 타일 + 3종 가로 분포 필터 막대) + 2단 테이블/카드 전환 리스트**로 구성해 모바일 첫 화면 가독성을 극대화합니다.
3. **RS 80+ 주도주 중심의 경량·고밀도 탐색**: 전 종목 대신 추세추종 기준 `RS >= 80` 상위 주도주 풀(약 450~500종목)에 집중함으로써 데이터 페이로드를 크게 줄이고 모바일에서도 즉각적인 필터링·정렬을 제공합니다.

## What Changes

- **`종목 > RS` (`/stock/rs`) 2단 대시보드 전면 고도화**:
  - **1단 (컴팩트 RS 요약 및 분포 필터 카드)**:
    - 클릭 가능한 대형 KPI 타일 2개: **`RS 80+`** (주도주 풀, Emerald) / **`RS 가속`** (`rs >= 80` 중 `rs_6m > 0 AND rs_1m > rs_3m AND rs_3m > rs_6m`, Violet, `RS 80+` 대비 비중 `%` 표시, 클릭 시 가속 종목만 토글 필터링).
    - 3종의 클릭 가능한 구간별 가로 분포 막대(`시장` KOSPI/KOSDAQ · `거래대금` `~100억`/`~500억`/`500억+` · `시가총액` `~2천억`/`~1조`/`1조+`)와 조건부 `필터 초기화` / `표시 N 종목` 상태 바를 제공합니다.
    - 데스크톱(`lg` 이상)에서는 좌측 KPI 타일(5열)과 우측 3종 분포 막대(7열)를 나란히 배치해 세로 높이를 최소화합니다.
  - **2단 (테이블/카드 보기 전환 `RS 80+` 종목 리스트)**:
    - 기존 검색창·패싯 필터 툴바를 제거하고 상단 요약 카드가 인터랙티브 필터 역할을 수행합니다.
    - 우측 상단에 아이콘 전용 `테이블` / `카드` 보기 전환 버튼(`localStorage` 유지, 기본값 `테이블`)을 제공합니다.
    - **테이블 뷰**: 데스크톱 12열(정렬 가능, `window.TableSort` 재사용, `가속`·`ATH`·`52WH` 배지 포함) / 모바일(`<768px`) 핵심 3열(`종목명`, `현재가·등락률`, `RS`).
    - **카드 뷰**: `1/2/3열` 반응형 그리드 위에 `RS` 점수 배지, `가속`·`ATH`/`52WH` 배지 및 4열 기간별 RS(`1M · 3M · 6M · 12M`)를 표시합니다.
    - 카드·테이블 행 클릭 시 기존 `Stock Drawer`(`partials/stock/stock_drawer.html`)가 서버 재요청 없이 즉시 열립니다.
- **소메뉴 라벨 간결화 (`RS 랭킹` → `RS`)**:
  - `시장 > 랭킹`과 명칭 혼동을 줄이고 향후 `종목 > 필터` 추가 시 모바일 서브탭 가독성을 높이기 위해 데스크톱 Navbar `종목` 드롭다운과 `partials/stock/_subnav.html`의 라벨을 `RS`로 통일합니다(URL `/stock/rs`, 레거시 리다이렉트 `/rs`, `/stock`은 그대로 유지).
- **Tinybird 신규 분석 파이프 추가**:
  - `rs_leader_stocks`: 당일 보통주 중 거래정지(`amount == 0`)를 제외한 `rs >= 80` 종목 반환.
- **Non-Goals (범위 외)**:
  - 일일 KRX 수집 스크립트(`scripts/`) 및 Tinybird 기존 데이터소스 스키마 변경은 수행하지 않습니다.
  - 백분위 기반 `RS 80+` 종목 수 20거래일 추이 차트는 이론적 브레드스 정보량이 낮아 포함하지 않습니다.
  - `종목 > 필터`(`/stock/filter`) 스크리너 신설과 기존 `all_rs_stocks` 파이프 삭제(향후 `종목 > 필터`에서 재사용 가능)는 본 변경에 포함하지 않습니다.

## Capabilities

### Modified Capabilities
- `rs-dashboard`: 전 종목 검색·패싯 테이블에서 `RS 80+` / `RS 가속(1M > 3M > 6M)` 기반 2단 대시보드(1단 컴팩트 요약·3종 분포 필터 카드 + 2단 테이블/카드 전환 리스트) 및 소메뉴 라벨 `RS`로 개편
- `rs-stock-drawer`: `/stock/rs`의 테이블 행뿐만 아니라 신규 카드 뷰(`article.rs-card`) 클릭 시에도 서버 재요청 없이 공통 상세 드로어(`stock_drawer.html`) 오픈 지원

## Impact

- **영향받는 시스템 레이어**:
  - **`tinybird/`**: `tinybird/pipes/rs_leader_stocks.py` 신설 및 `tinybird/pipes/__init__.py`, `tinybird/client.py` 등록.
  - **`app/crud/` & `app/routes/`**: `app/crud/stock/rs.py` 리팩토링(`get_rs_dashboard_data`, `is_rs_accelerating`, `rs_accel_pct` 산출), `app/routes/views/stock/rs.py` 업데이트.
  - **`app/templates/`**: `base.html`(라벨 `RS`), `partials/stock/_subnav.html`(라벨 `RS`), `pages/stock/rs.html`(2단 대시보드 셸 + `rsDashboard` Alpine 컴포넌트), `partials/stock/rs_content.html`(신설, 기존 `rs_table.html` 제거).
  - **`scripts/` & `app/models.py`**: 변경 없음.
