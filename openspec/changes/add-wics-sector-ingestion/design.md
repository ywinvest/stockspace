# Design

## Context

`stockspace`는 현재 Tinybird(ClickHouse) 단일 분석 저장소 위에 `krx_daily_stocks`, `krx_daily_adjusted_stocks`, `krx_daily_indices` 3개 데이터소스를 운영하고 있습니다. 섹터 분석 메뉴(`/sector`)를 구축하기 위한 1단계로, 국내 증시 실무 표준인 WICS 분류를 기존 파이프라인과 동일한 패턴으로 Tinybird에 적재해야 합니다.

## Goals / Non-Goals

- **Goals**:
  - WiseIndex WICS 10개 대분류(섹터) + 28개 중분류(산업군)를 단일 요청 사이클(28회 GET)로 수집하여 일별 Point-in-Time 스냅샷으로 저장.
  - Supabase 등 별도 RDBMS를 도입하지 않고 Tinybird(ClickHouse) `MergeTree` 단독으로 일별 스냅샷 적재.
  - 향후 `krics` 또는 `naver_theme`(N:M) 등 다른 분류 체계를 추가해도 스키마를 변경하지 않도록 `source` 컬럼 기반 확장성 확보.
  - `--date` 지정 실행 및 `--dry-run` 검증 지원으로 일일 자동화 및 과거 날짜 수동 적재 모두 대응.
- **Non-Goals**:
  - 네이버 금융 테마 크롤링 및 N:M 테마 데이터 적재.
  - 섹터 사전 집계 테이블(`krx_daily_sector_stats`) 생성 — 일별 2,400여 행 규모에서는 Tinybird Pipe 조인이 수십 ms 이내로 처리되며, `backfill_krx_adjusted_stocks.py`로 수정주가/RS가 사후 보정될 때 집계 테이블과의 정합성 괴리를 방지하기 위해 원천 매핑만 단일 소스로 유지.
  - `/sector` 웹 UI 및 Tinybird 조회용 Pipe 작성(다음 단계에서 진행).

## Decisions

### 1. 데이터소스 스키마: `krx_daily_stock_sectors`
- **컬럼 구성**:
  - `date` (`Date`): 기준 거래일 (`YYYY-MM-DD`)
  - `code` (`String`): 6자리 KRX 종목코드 (`CMP_CD`)
  - `name` (`String`): 종목명 (`CMP_KOR`)
  - `source` (`String`): 분류 체계 식별자 (이번 단계는 고정값 `"wics"`)
  - `sector_code` (`String`): 대분류 코드 (`SEC_CD`, 예: `G45`)
  - `sector_name` (`String`): 대분류 명칭 (`SEC_NM_KOR`, 예: `IT`)
  - `industry_code` (`String`): 중분류(산업군) 코드 (`IDX_CD`, 예: `G4530`)
  - `industry_name` (`String`): 중분류 명칭 (`IDX_NM_KOR`에서 `"WICS "` 접두사 제거, 예: `반도체와반도체장비`)
  - `wgt` (`Float32`): 해당 산업군 내 시가총액 비중(%) (`WGT`)
- **엔진 및 키**:
  - `MergeTree`, `partition_key: "toYYYYMM(date)"`
  - `sorting_key: ["date", "source", "sector_code", "industry_code", "code"]`
  - 섹터/산업군별 드릴다운 및 특정 일자 전체 조인 모두에 최적화된 정렬 키.

### 2. WiseIndex API 수집 방식
- **엔드포인트**: `https://www.wiseindex.com/Index/GetIndexComponets?ceil_yn=0&dt={YYYYMMDD}&sec_cd={industry_code}`
- **28개 산업군 코드 목록**:
  - `G1010`(에너지), `G1510`(소재), `G2010`(자본재), `G2020`(상업서비스와공급품), `G2030`(운송), `G2510`(자동차와부품), `G2520`(내구소비재와의류), `G2530`(호텔,레스토랑,레저등), `G2550`(소매(유통)), `G2560`(교육서비스), `G3010`(식품과기본식료품소매), `G3020`(식품,음료,담배), `G3030`(가정용품과개인용품), `G3510`(건강관리장비와서비스), `G3520`(제약과생물공학), `G4010`(은행), `G4020`(증권), `G4030`(다각화된금융), `G4040`(보험), `G4050`(부동산), `G4510`(소프트웨어와서비스), `G4520`(기술하드웨어와장비), `G4530`(반도체와반도체장비), `G4535`(전자와 전기제품), `G4540`(디스플레이), `G5010`(전기통신서비스), `G5020`(미디어와엔터테인먼트), `G5510`(유틸리티).
  - 2026-12-30 실측 결과 10개 대분류 합계(`2,439`종목)와 28개 산업군 합계(`2,439`종목)가 정확히 일치함을 확인.
- **HTTP 안정성**: `http_utils.create_retry_session(["GET"], status_forcelist=(429, 500, 502, 503, 504))`와 `Mozilla/5.0` User-Agent 헤더를 사용하여 일시적 네트워크 오류 및 서버 리셋에 대응.

### 3. 멱등성 및 안전장치
- `check_existing_records` 호출 시 `date = '{target_date}' AND source = 'wics'` 조건을 확인(또는 `tinybird_utils`를 활용해 조건부 삭제)하여, 향후 다른 `source` 데이터가 공존하더라도 `wics` 레코드만 안전하게 교체.
- 수집된 행 수가 0건이면 기존 데이터 삭제 없이 즉시 예외를 발생시켜 운영 데이터 유실을 방지.

## Risks / Trade-offs

- **WiseIndex 비공식 공개 엔드포인트 의존성**: WiseIndex가 신규 산업군 코드를 신설하거나 URL 구조를 변경할 수 있음 → 수집 스크립트에서 총 수집 종목 수와 10개 대분류 커버리지를 로그로 출력하고, 0건 실패 시 워크플로우 실패로 즉시 인지 가능하게 구성.
- **과거 날짜 데이터**: WiseIndex가 과거 `dt` 파라미터를 지원하므로 필요 시 `--date` 루프로 백필 가능하지만, 이번 1단계에서는 일일 적재 스크립트 구현 및 최신 거래일 실적재 검증에 집중.
