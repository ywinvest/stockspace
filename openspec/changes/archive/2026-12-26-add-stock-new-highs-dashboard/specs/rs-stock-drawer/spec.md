# rs-stock-drawer Delta Specification

## MODIFIED Requirements

### Requirement: Client-Side Drawer Activation and Dismissal
시스템은 `/stock/rs` 테이블 행(`tr.stock-row`) 및 `/stock/new-highs` 종목 카드(`article.stock-card`)·테이블 행 클릭 시 DOM에 바인딩된 종목 데이터만으로 `Alpine.data('stockDrawer', ...)`가 내장된 공통 상세 드로어(`stock_drawer.html`)를 즉시 열고, 닫기 버튼·배경 오버레이·`Escape` 키로 닫을 수 있어야 한다(SHALL).

#### Scenario: Opening shared drawer from RS row or New-Highs card/table row without API round-trip
- **WHEN** 사용자가 `/stock/rs` 테이블 행 또는 `/stock/new-highs`의 종목 카드나 테이블 행을 클릭한다
- **THEN** 시스템은 별도 HTTP 요청 없이 바인딩된 종목 데이터를 `open-stock-drawer` 커스텀 이벤트로 전달하여 공통 상세 드로어(`stock_drawer.html`)를 즉시 오픈한다

#### Scenario: Dismissing the open drawer
- **WHEN** 드로어가 열린 상태에서 사용자가 헤더 닫기(`✕`) 버튼을 누르거나 배경 오버레이를 클릭하거나 `Escape` 키를 입력한다
- **THEN** 상세 드로어가 즉시 닫히고 기존 페이지의 뷰 모드(카드/테이블)·정렬·스크롤·필터 상태가 그대로 유지된다
