# Design: `종목 > RS` 2단 대시보드 고도화 (`redesign-rs-dashboard`)

## Context

`종목 > 신고가`(`/stock/new-highs`)는 **1단 요약 카드 + 2단 카드/테이블 전환 리스트** 구조로 운영 중입니다. `/stock/rs`도 동일한 2단 대시보드 패턴으로 통일하되, `RS` 지표의 수학적 특성(횡단면 백분위 순위)에 맞춰 **불필요한 20거래일 종목 수 막대 차트는 배제**하고, **`RS 80+` / `RS 가속`(`1M > 3M > 6M`) KPI 타일과 시장·거래대금·시총 분포 막대**로 압축된 고밀도 요약 카드를 제공합니다.

## Goals / Non-Goals

- **Goals**:
  - `rs_leader_stocks` Tinybird 파이프 신설 (기존 데이터소스 스키마 변경 없음)
  - `/stock/rs`를 컴팩트 1단 요약 카드 + 2단 테이블/카드 아이콘 전환 구조로 개편
  - 모바일에서도 첫 화면에 요약 카드와 주도주 리스트가 함께 보이도록 세로 높이를 최소화
  - `RS 80+` · `RS 가속` KPI 타일과 `시장`/`거래대금`/`시가총액` 분포 막대의 실시간 교집합 필터링
  - `종목` 소메뉴 및 Navbar 드롭다운 라벨을 `RS`로 간결화
- **Non-Goals**:
  - `scripts/` 수집 로직 및 Tinybird 데이터소스 스키마 변경
  - `RS 80+` 백분위 종목 수 20거래일 차트 (백분위 특성상 매일 전체의 ~20%로 고정되어 시장 브레드스 정보량이 낮음)
  - `all_rs_stocks` 파이프 삭제 (향후 `종목 > 필터`에서 재사용 예정)

## Decisions

### 1. `RS 가속` (`is_rs_accelerating`) 지표 정의 및 엣지 케이스
- **공식**: `rs >= 80 AND rs_6m > 0 AND rs_1m > rs_3m AND rs_3m > rs_6m`
- **이유**:
  - 같은 종합 `RS 80+` 종목이라도 과거 급등으로 버티는 둔화주(`6M > 3M > 1M`)와 최근 수급이 가속되며 부상하는 신선한 주도주(`1M > 3M > 6M`)를 구분할 수 있습니다.
  - `rs_6m > 0` 조건을 명시하여 6개월 미만 신규 상장 종목(`rs_6m == 0`)이 오탐되지 않도록 방지합니다.
  - 요약 카드의 `RS 가속` 타일에는 절대 종목 수와 함께 `RS 80+` 대비 비중(`rs_accel_pct`, %)을 병기합니다.

### 2. Tinybird 신규 파이프 `rs_leader_stocks` 설계
- 파라미터: `target_date` (`Date`), `min_rs` (`Float32`, 기본 `80.0`)
- `filtered_stocks`: `krx_daily_stocks`에서 `date = {{Date(target_date)}}`, `amount > 0`, 스팩(`.*스팩.*`)·비보통주(`.*[579KLMNO]$`) 제외.
- `filtered_adjusted`: `krx_daily_adjusted_stocks`에서 `date = {{Date(target_date)}}`, `rs >= {{Float32(min_rs, 80.0)}}`.
- `joined_leaders`: `ANY INNER JOIN` 후 `ORDER BY i.rs DESC, i.rs_1m DESC, i.rs_3m DESC, i.rs_6m DESC, i.rs_12m DESC, s.marcap DESC LIMIT 2000`.

### 3. 컴팩트 1단 레이아웃 & 컬러 토큰
- **데스크톱(`lg` 이상)**: 12컬럼 그리드 좌측 5컬럼에 `RS 80+`(Emerald) / `RS 가속`(Violet) 2열 KPI 타일, 우측 7컬럼에 `시장` · `거래대금` · `시가총액` 3종 가로 분포 막대를 배치하여 카드 높이를 약 130px 수준으로 압축합니다.
- **모바일(`lg` 미만)**: 상단 2열 KPI 타일 + 하단 3종 가로 분포 막대로 간결하게 쌓여 첫 화면 하단에 바로 종목 리스트가 노출됩니다.

### 4. 2단 보기 모드 및 정렬
- **기본 보기 모드**: `table` (`localStorage('rsViewMode')` 저장).
- **클라이언트 필터링 & 정렬**: `RS 80+` 풀(~500종목)에 대해 Alpine.js `x-show`로 요약 카드 필터를 즉각 반영하고, 테이블 행(`tr.stock-row`)은 기존 공용 `window.TableSort.sortTbodyRows`로 정렬합니다.
