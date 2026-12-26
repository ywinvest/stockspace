# Proposal

## Why

현재 `stockspace`의 `종목` 메뉴는 단일 페이지(`/stock/rs`)로만 구성되어 있으며, 52주 신고가(`52WH`) 및 역사적 신고가(`ATH`) 종목은 RS 테이블 내부의 패싯 필터 칩으로만 조회할 수 있습니다. 또한 `시장`과 `종목` 화면 전반에 걸쳐 향후 소메뉴 확장이 가능한 공통 서브 네비게이션과 일관된 기준일 선택 UX가 필요합니다.

1. **신고가 전용 탐색 진입점 부재**: 핵심 돌파 신호인 52주 신고가·역사적 신고가(ATH)와 최근 20거래일 신고가 브레드스 추이·평균선·구간별 분포를 전용 화면에서 한눈에 확인할 수 없습니다.
2. **도메인 공통 소메뉴 및 기준일 UX 통일 필요**: `종목`(`RS 랭킹` | `신고가`)과 `시장`(`시장 현황` 및 향후 하위 메뉴)에서 일관된 위치·스타일의 완전 불투명 고정 서브 헤더와 날짜별 조회 경험이 필요합니다.
3. **검증되지 않은 임의 지표 및 이모티콘 배제**: 국내 증시 백테스트가 완료되지 않은 보조 지표(`DCR`, `RVOL`, `A+` 등)나 중복 스포트라이트 카드·검색창·이모티콘은 제외하고, 순수 신고가 팩트 중심의 고밀도 금융 UI로 구성합니다.

## What Changes

- **공통 고정 도메인 서브 헤더(`_domain_subnav.html`) 도입**:
  - 상단 Navbar(`64px`) 바로 아래에 완전 불투명(`bg-base-200 border-b border-base-300`) Sticky 서브 헤더(`sticky top-16 z-40`)를 배치합니다.
  - 좌측은 모바일·데스크톱 모두 줄바꿈 없이 가로 스크롤되는 소메뉴 탭 바(`신고가` 탭은 정상 봉우리 아웃라인 SVG 아이콘 적용), 우측은 기존 RS 랭킹 스타일과 동일한 고정 기준일 선택기로 구성합니다.
  - 데스크톱 Navbar의 `종목` 메뉴에는 `RS 랭킹`(`/stock/rs`)·`신고가`(`/stock/new-highs`) 드롭다운을 추가하고, 기존 `rs.html` 툴바 내 중복 날짜 입력기를 제거합니다.
- **시장(`/market`) 날짜별 조회 지원**:
  - `latest_market_indices` 파이프에 선택적 `target_date` 파라미터(`date <= target_date`)를 추가하여 `/market`에서도 과거 거래일 기준 KOSPI/KOSDAQ 추세 신호와 RS Top 5를 조회할 수 있도록 확장합니다.
- **신고가 전용 2단 대시보드(`/stock/new-highs`) 신설**:
  - **1단 (통합 20거래일 브레드스 및 분포 필터 카드)**:
    - 클릭 가능한 대형 KPI 타일(`52주 신고가` Amber / `역사적 신고가` Rose)로 돌파 유형 필터링을 지원합니다.
    - `최근 20거래일 추이` 순수 SVG 막대 차트는 활성 필터(`52W`/`ATH`, `전체`/`KOSPI`/`KOSDAQ`)와 실시간 연동되며, 동적 20거래일 평균 가로 점선(`평균 N`)과 스케일 왜곡 없는 하단 외부 3지점(`시작 · 중간 · 종료`) HTML 날짜 라벨을 표시합니다.
    - 하단 3종의 클릭 가능한 구간별 가로 분포 막대(`시장` DaisyUI `info`/`secondary` · `거래대금` Emerald 3단계 `~100억`/`~500억`/`500억+` · `시가총액` Indigo 3단계 `~2천억`/`~1조`/`1조+`)와 조건부 `필터 초기화` / `표시 N 종목` 상태 바를 제공합니다.
  - **2단 (아이콘 전용 카드/테이블 보기 전환 종목 리스트)**:
    - 우측 상단에 텍스트 없는 아이콘 전용 `카드` / `테이블` 보기 전환 버튼(`localStorage` 유지, 기본값 `카드`)을 제공합니다.
    - **카드 뷰**: `1/2/3열` 반응형 그리드 위에 한글 배지(`역사적신고가` / `52주신고가`)와 4열 핵심 지표(`직전 최고가` · `돌파율` · `거래대금` · `RS`)를 표시합니다.
    - **테이블 뷰**: `/stock/rs` 테이블과 동일한 시각 스타일(`ATH` / `52WH` 배지, `▲`/`▼` 등락률, RS 아웃라인 배지, `KOSPI`/`KOSDAQ` 배지)을 공유하며, 데스크톱 9개 정렬 가능 컬럼과 모바일(`<768px`) 핵심 3컬럼(`종목명`, `등락률(%)`, `RS`)을 제공합니다.
- **Tinybird 신규 분석 파이프 추가**:
  - 기존 데이터소스 스키마 변경 없이 당일 신고가 돌파 종목을 반환하는 `new_high_stocks` 파이프와 최근 `days`(기본 `20`) 거래일 브레드스 시계열을 반환하는 `new_high_breadth_history` 파이프를 추가합니다.
- **공통 종목 상세 드로어 및 백엔드 헬퍼 통합**:
  - `rs_drawer.html`을 삭제하고 Alpine.js `stockDrawer` 등록이 내장된 공통 `stock_drawer.html`로 단일화하여 `/stock/rs` 행과 `/stock/new-highs` 카드·테이블 행에서 서버 재요청 없이 재사용합니다.
  - 돌파 판정·돌파율·드로어 페이로드 생성(`app/crud/stock/__init__.py`) 및 페이지/파셜 엣지 캐시 헤더 선택(`app/routes/views/_cache.py`)을 공통 모듈로 추출합니다.
- **Non-Goals (범위 외)**:
  - 일일 KRX 수집 스크립트(`scripts/`) 및 Tinybird 기존 데이터소스 스키마 변경은 수행하지 않습니다.
  - 국내 증시 백테스트 미검증 지표(`DCR`, `RVOL`, `정배열`, `MA20 이격`, `첫돌파`, `A+ 셋업`), `신고가 근접(-5%)` 탭, 스포트라이트 카드, 검색창, 업종별 히트맵, 드로어 캔들 차트는 본 변경에 포함하지 않습니다.
  - 기존 `/stock/rs`의 `신고가` 필터 칩은 RS 상위권과의 교집합 탐색용으로 유지합니다.

## Capabilities

### New Capabilities
- `new-highs-dashboard`: 52주 신고가·역사적 신고가(ATH) 전용 2단 대시보드(`/stock/new-highs`, `/partials/stocks/new-highs`), 최근 20거래일 시장 신고가 브레드스 SVG 차트(20일 평균 점선 및 외부 날짜 라벨), 대형 KPI 타일·3종 가로 분포 막대 필터링, 아이콘 전용 카드/테이블 보기 전환 계약

### Modified Capabilities
- `market-dashboard`: 공통 고정 도메인 서브 헤더(`_domain_subnav.html`) 적용, 선택적 `?date=YYYY-MM-DD` 과거 거래일 조회 및 차등 파셜 엣지 캐싱 지원
- `rs-dashboard`: 공통 고정 도메인 서브 헤더(`_domain_subnav.html`), 데스크톱 Navbar `종목` 드롭다운, 툴바 내 중복 날짜 입력기 제거 및 `[data-actual-date]` 기준일 동기화
- `rs-stock-drawer`: 공통 상세 드로어(`stock_drawer.html`) 단일화 및 `/stock/rs` 테이블 행과 `/stock/new-highs` 카드·테이블 행에서의 서버 재요청 없는 재사용

## Impact

- **영향받는 시스템 레이어**:
  - **`tinybird/`**: `new_high_stocks.py`, `new_high_breadth_history.py` 추가, `latest_market_indices.py`에 선택적 `target_date` 추가, `tinybird/pipes/__init__.py` 및 `tinybird/client.py` 등록.
  - **`app/crud/` & `app/routes/`**: `app/crud/stock/__init__.py`, `app/crud/stock/new_highs.py`, `app/routes/views/_cache.py`, `app/routes/views/stock/new_highs.py` 신설 및 `app/crud/stock/rs.py`, `app/crud/market.py`, `app/routes/views/stock/__init__.py`, `app/routes/views/stock/rs.py`, `app/routes/views/market.py` 리팩토링.
  - **`app/templates/`**: `base.html`, `partials/_domain_subnav.html`, `partials/stock/_subnav.html`, `partials/market/_subnav.html`, `partials/stock/stock_drawer.html`(구 `rs_drawer.html` 제거), `pages/market.html`, `partials/market_status.html`, `pages/stock/rs.html`, `partials/stock/rs_table.html`, `pages/stock/new_highs.html`, `partials/stock/new_highs_content.html`.
  - **`scripts/`**: 변경 없음.
