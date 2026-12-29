# rs-stock-drawer Specification

## Purpose

RS 대시보드 테이블에서 선택한 종목의 핵심 가격·수급·기간별 상대강도(RS) 및 52주·역사적 최고가 대비 돌파·괴리율을 추가 서버 요청 없이 즉시 확인하는 반응형 종목 상세 드로어 동작을 정의합니다.

## Requirements

### Requirement: Client-Side Drawer Activation and Dismissal
시스템은 `/stock/rs` 테이블 행(`tr.stock-row`)·카드(`article.rs-card`), `/stock/new-highs` 종목 카드(`article.stock-card`)·테이블 행, `/stock/screener` 결과 테이블 행(`tr.stock-row`), 그리고 `/market/ranking` 랭킹 테이블 행 클릭 시 DOM에 바인딩된 종목 데이터만으로 `Alpine.data('stockDrawer', ...)`가 내장된 공통 상세 드로어(`stock_drawer.html`)를 즉시 열고, 닫기 버튼·배경 오버레이·`Escape` 키 및 모바일 바텀 시트(`768px` 미만) 아래로 스와이프 제스처로 닫을 수 있어야 한다(SHALL).

#### Scenario: Opening shared drawer from RS row/card or New-Highs card/table row without API round-trip
- **WHEN** 사용자가 `/stock/rs` 테이블 행·카드 또는 `/stock/new-highs`의 종목 카드나 테이블 행을 클릭한다
- **THEN** 시스템은 별도 HTTP 요청 없이 바인딩된 종목 데이터를 `open-stock-drawer` 커스텀 이벤트로 전달하여 공통 상세 드로어(`stock_drawer.html`)를 즉시 오픈하고, 닫을 때 현재 보기 모드(테이블/카드)·필터·정렬·스크롤 상태를 그대로 유지한다

#### Scenario: Opening shared drawer from Stock Screener row without API round-trip
- **WHEN** 사용자가 `/stock/screener`의 결과 테이블 행을 클릭한다
- **THEN** 시스템은 별도 HTTP 요청 없이 바인딩된 종목 데이터를 `open-stock-drawer` 커스텀 이벤트로 전달하여 공통 상세 드로어(`stock_drawer.html`)를 즉시 오픈하고, 닫을 때 현재 필터·정렬·스크롤 상태를 그대로 유지한다

#### Scenario: Opening shared drawer from Market Ranking row without API round-trip
- **WHEN** 사용자가 `/market/ranking`의 랭킹 테이블 행을 클릭한다
- **THEN** 시스템은 별도 HTTP 요청 없이 바인딩된 종목 데이터를 `open-stock-drawer` 커스텀 이벤트로 전달하여 공통 상세 드로어(`stock_drawer.html`)를 즉시 오픈하고, 닫을 때 현재 활성 기준 탭·시장 탭·스크롤 위치를 그대로 유지한다

#### Scenario: Dismissing the open drawer
- **WHEN** 드로어가 열린 상태에서 사용자가 헤더 닫기(`✕`) 버튼을 누르거나 배경 오버레이를 클릭하거나 `Escape` 키를 입력한다
- **THEN** 상세 드로어가 즉시 닫히고 기존 페이지의 뷰 모드(카드/테이블)·정렬·스크롤·필터 상태가 그대로 유지된다

#### Scenario: Dismissing mobile bottom sheet drawer via downward swipe
- **WHEN** 모바일(`768px` 미만)에서 종목 상세 드로어가 열린 상태로 헤더·드래그 핸들 영역 또는 본문 스크롤 최상단(`scrollTop <= 0`)에서 아래로 드래그한다
- **THEN** 시트가 손가락 이동에 맞춰 1:1로 실시간 하강(`translate3d`)하며 브라우저 Pull-to-Refresh를 차단하고, 임계 거리(`min(120px, max(80px, height * 25%))`) 이상 당기거나 빠른 하향 플릭(`dy >= 40px` 및 속도 `>= 0.45px/ms`) 시 부드럽게 닫히고, 미만일 경우 원래 위치로 복귀한다

### Requirement: Responsive Slide-Over and Bottom Sheet Presentation
시스템은 데스크톱(`768px` 이상)에서는 우측 슬라이드오버 패널로, 모바일(`768px` 미만)에서는 상단바와 하단 도크 위에 덮이며 상단 드래그 핸들 바를 포함한 하단 바텀 시트로 드로어를 렌더링해야 한다(SHALL).

#### Scenario: Desktop right slide-over vs mobile bottom sheet
- **WHEN** 종목 상세 드로어가 활성화된다
- **THEN** `768px` 이상 화면에서는 너비 `450px`의 우측 사이드 패널로 열리고, `767px` 이하 화면에서는 높이 `85vh`의 상단 드래그 핸들이 포함된 하단 라운드 바텀 시트로 슬라이드 업된다

### Requirement: Stock Detail Metrics, Chart Placeholder, and High Distance Display
시스템은 드로어 내부에 고정 헤더(종목명, `ATH`/`52WH` 배지, 코드·시장), 차트 준비중 영역, 그리고 현재가·등락률·기간별 RS(`rs`, `1M`, `3M`, `6M`, `12M`)·52주 최고가·역사적 최고가·시가총액·거래대금 그리드를 표시해야 한다(SHALL).

#### Scenario: Breakout and drawdown percentage formatting against reference highs
- **WHEN** 종목의 전일 기준 최고가(`prev_high_52w` 또는 `prev_high_all_time`)가 `0`보다 크다
- **THEN** 시스템은 해당 최고가와 함께 종가 기준 괴리율(`pct_from_52w_high`, `pct_from_all_time_high`)을 산출하여 `0%` 초과 시 상승 강조(`+X.XX%`), `0%` 이하 시 하락 색상(`-X.XX%` 또는 `0.00%`)으로 표시한다

#### Scenario: Missing reference high fallback
- **WHEN** 신규 상장 등으로 `prev_high_52w` 또는 `prev_high_all_time` 값이 `0` 이하이다
- **THEN** 해당 최고가 값과 괴리율 위치에 모두 `'-'`를 표시한다
