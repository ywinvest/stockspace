# rs-stock-drawer Delta Specification

## MODIFIED Requirements

### Requirement: Client-Side Drawer Activation and Dismissal
시스템은 `/stock/rs` 테이블 행(`tr.rs-row`)·카드(`article.rs-card`), `/stock/new-highs` 종목 카드(`article.stock-card`)·테이블 행, 그리고 `/market/ranking` 랭킹 테이블 행 클릭 시 DOM에 바인딩된 종목 데이터만으로 `Alpine.data('stockDrawer', ...)`가 내장된 공통 상세 드로어(`stock_drawer.html`)를 즉시 열고, 닫기 버튼·배경 오버레이·`Escape` 키로 닫을 수 있어야 한다(SHALL).

#### Scenario: Opening shared drawer from RS card or table row without API round-trip
- **WHEN** 사용자가 `/stock/rs`의 테이블 행 또는 카드 뷰의 종목 카드를 클릭한다
- **THEN** 시스템은 별도 HTTP 요청 없이 바인딩된 종목 데이터를 `open-stock-drawer` 커스텀 이벤트로 전달하여 공통 상세 드로어(`stock_drawer.html`)를 즉시 오픈하고, 닫을 때 현재 보기 모드(테이블/카드)·요약 카드 필터·정렬·스크롤 상태를 그대로 유지한다
