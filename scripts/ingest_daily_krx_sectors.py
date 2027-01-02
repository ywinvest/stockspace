import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import sys
import time
import pandas as pd
import requests
from dotenv import load_dotenv

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from date_utils import is_trading_date, parse_target_date
from http_utils import create_retry_session
from tinybird.client import tinybird
from tinybird_utils import (
    TINYBIRD_API_URL,
    TINYBIRD_TOKEN,
    delete_existing_records,
    upload_parquet_to_tinybird,
)

DATASOURCE_NAME = "krx_daily_stock_sectors"
SOURCE_NAME = "wics"
WISEINDEX_URL = "https://www.wiseindex.com/Index/GetIndexComponets"
NAVER_INDUSTRY_LIST_URL = "https://m.stock.naver.com/api/stocks/industry"
NAVER_INDUSTRY_DETAIL_URL = "https://m.stock.naver.com/api/stocks/industry/{industry_no}"
BROWSER_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
}

# Complete 28 WICS industry group codes covering all 10 WICS sectors (G10~G55)
WICS_INDUSTRY_CODES: tuple[str, ...] = (
    "G1010",  # 에너지
    "G1510",  # 소재
    "G2010",  # 자본재
    "G2020",  # 상업서비스와공급품
    "G2030",  # 운송
    "G2510",  # 자동차와부품
    "G2520",  # 내구소비재와의류
    "G2530",  # 호텔,레스토랑,레저등
    "G2550",  # 소매(유통)
    "G2560",  # 교육서비스
    "G3010",  # 식품과기본식료품소매
    "G3020",  # 식품,음료,담배
    "G3030",  # 가정용품과개인용품
    "G3510",  # 건강관리장비와서비스
    "G3520",  # 제약과생물공학
    "G4010",  # 은행
    "G4020",  # 증권
    "G4030",  # 다각화된금융
    "G4040",  # 보험
    "G4050",  # 부동산
    "G4510",  # 소프트웨어와서비스
    "G4520",  # 기술하드웨어와장비
    "G4530",  # 반도체와반도체장비
    "G4535",  # 전자와 전기제품
    "G4540",  # 디스플레이
    "G5010",  # 전기통신서비스
    "G5020",  # 미디어와엔터테인먼트
    "G5510",  # 유틸리티
)

REQUIRED_COLUMNS: list[str] = [
    "date",
    "code",
    "name",
    "source",
    "sector_code",
    "sector_name",
    "industry_code",
    "industry_name",
    "sub_industry_code",
    "sub_industry_name",
    "wgt",
]


def normalize_wics_industry_name(raw_name: str) -> str:
    """Strip leading 'WICS ' prefix from WiseIndex industry group names."""
    cleaned = str(raw_name or "").strip()
    if cleaned.upper().startswith("WICS "):
        return cleaned[5:].strip()
    return cleaned


def fetch_wics_industry_components(
    industry_code: str,
    dt_compact: str,
    session: requests.Session,
) -> list[dict]:
    """Fetch component stocks for a single WICS industry group on dt_compact (YYYYMMDD)."""
    params = {
        "ceil_yn": "0",
        "dt": dt_compact,
        "sec_cd": industry_code,
    }
    response = session.get(
        WISEINDEX_URL,
        params=params,
        headers=BROWSER_HEADERS,
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("list") or []


def _fetch_naver_industry_stocks(
    industry_no: str,
    industry_name: str,
    session: requests.Session | None = None,
) -> list[tuple[str, str, str]]:
    """Fetch all constituent stock codes for one Naver Finance industry (WICS Level 3)."""
    sess = session or create_retry_session(
        allowed_methods=["GET"],
        status_forcelist=(429, 500, 502, 503, 504),
        total=3,
        backoff_factor=1.0,
    )
    results: list[tuple[str, str, str]] = []
    page = 1
    page_size = 100
    while True:
        resp = sess.get(
            NAVER_INDUSTRY_DETAIL_URL.format(industry_no=industry_no),
            params={"page": page, "pageSize": page_size},
            headers=BROWSER_HEADERS,
            timeout=15,
        )
        resp.raise_for_status()
        if not resp.text.strip():
            break
        payload = resp.json()
        stocks = payload.get("stocks") or []
        for st in stocks:
            code = str(st.get("itemCode") or "").strip()
            if code:
                results.append((code, industry_no, industry_name))
        if len(stocks) < page_size:
            break
        page += 1
    return results


def fetch_naver_sub_industry_map(
    session: requests.Session | None = None,
    max_workers: int = 4,
) -> dict[str, tuple[str, str]]:
    """Fetch Naver Finance 79 industries (WICS Level 3 sub-industries) as {code: (no, name)}."""
    sess = session or create_retry_session(
        allowed_methods=["GET"],
        status_forcelist=(429, 500, 502, 503, 504),
        total=3,
        backoff_factor=1.5,
    )
    print("📥 2. Fetching Naver Finance industries (WICS Level 3 sub-industries)...", flush=True)
    t0 = time.time()

    list_resp = sess.get(
        NAVER_INDUSTRY_LIST_URL,
        params={"page": 1, "pageSize": 100},
        headers=BROWSER_HEADERS,
        timeout=15,
    )
    list_resp.raise_for_status()
    groups = list_resp.json().get("groups") or []

    mapping: dict[str, tuple[str, str]] = {}
    if not groups:
        return mapping

    if session is not None or max_workers <= 1:
        for g in groups:
            no_str = str(g.get("no") or "").strip()
            name_str = str(g.get("name") or "").strip()
            if not no_str or not name_str:
                continue
            for code, sub_no, sub_name in _fetch_naver_industry_stocks(no_str, name_str, session=sess):
                mapping.setdefault(code, (sub_no, sub_name))
    else:
        def _worker(g: dict) -> list[tuple[str, str, str]]:
            no_str = str(g.get("no") or "").strip()
            name_str = str(g.get("name") or "").strip()
            if not no_str or not name_str:
                return []
            return _fetch_naver_industry_stocks(no_str, name_str)

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            for items in executor.map(_worker, groups):
                for code, sub_no, sub_name in items:
                    mapping.setdefault(code, (sub_no, sub_name))

    print(
        f"  -> Mapped {len(mapping):,} stock codes across {len(groups)} Naver industries "
        f"in {time.time() - t0:.2f}s.",
        flush=True,
    )
    return mapping


def fetch_and_process_wics_sectors(
    target_date: str,
    session: requests.Session | None = None,
    industry_codes: tuple[str, ...] = WICS_INDUSTRY_CODES,
    sub_industry_map: dict[str, tuple[str, str]] | None = None,
    include_naver_sub_industry: bool = True,
) -> pd.DataFrame:
    """Fetch WICS Level 1/2 sectors and enrich with Naver Finance Level 3 sub-industries."""
    dt_compact = target_date.replace("-", "")
    sess = session or create_retry_session(
        allowed_methods=["GET"],
        status_forcelist=(429, 500, 502, 503, 504),
        total=3,
        backoff_factor=1.5,
    )

    print(
        f"📥 1. Fetching WICS sector classifications for {target_date} "
        f"({len(industry_codes)} industry groups)...",
        flush=True,
    )
    t0 = time.time()

    rows: list[dict] = []
    for idx_code in industry_codes:
        items = fetch_wics_industry_components(idx_code, dt_compact, sess)
        if items:
            rows.extend(items)

    if not rows:
        raise RuntimeError(
            f"WICS sector fetch returned 0 rows for {target_date}. Aborting to protect existing data."
        )

    df = pd.DataFrame(rows)
    df = df.rename(
        columns={
            "CMP_CD": "code",
            "CMP_KOR": "name",
            "SEC_CD": "sector_code",
            "SEC_NM_KOR": "sector_name",
            "IDX_CD": "industry_code",
            "IDX_NM_KOR": "industry_name",
            "WGT": "wgt",
        }
    )

    df["code"] = df["code"].fillna("").astype(str).str.strip()
    df = df[df["code"] != ""].copy()
    if df.empty:
        raise RuntimeError(
            f"WICS sector fetch produced 0 valid stock codes for {target_date}."
        )

    df = df.drop_duplicates(subset=["code"], keep="first").copy()

    if sub_industry_map is None:
        if include_naver_sub_industry:
            try:
                sub_industry_map = fetch_naver_sub_industry_map(session=session)
            except Exception as e:
                print(
                    f"⚠️ Naver Finance sub-industry fetch failed (falling back to empty): {e}",
                    flush=True,
                )
                sub_industry_map = {}
        else:
            sub_industry_map = {}

    df["date"] = target_date
    df["source"] = SOURCE_NAME
    df["name"] = df["name"].fillna("").astype(str).str.strip()
    df["sector_code"] = df["sector_code"].fillna("").astype(str).str.strip()
    df["sector_name"] = df["sector_name"].fillna("").astype(str).str.strip()
    df["industry_code"] = df["industry_code"].fillna("").astype(str).str.strip()
    df["industry_name"] = (
        df["industry_name"]
        .fillna("")
        .astype(str)
        .map(normalize_wics_industry_name)
    )
    df["sub_industry_code"] = df["code"].map(lambda c: sub_industry_map.get(c, ("", ""))[0]).astype(str)
    df["sub_industry_name"] = df["code"].map(lambda c: sub_industry_map.get(c, ("", ""))[1]).astype(str)
    df["wgt"] = pd.to_numeric(df["wgt"], errors="coerce").fillna(0.0).astype("float32")

    df = df[REQUIRED_COLUMNS].reset_index(drop=True)
    sector_cnt = df["sector_code"].nunique()
    industry_cnt = df["industry_code"].nunique()
    sub_matched = int((df["sub_industry_code"] != "").sum())
    sub_cnt = int(df.loc[df["sub_industry_code"] != "", "sub_industry_code"].nunique())
    print(
        f"  -> Processed {len(df):,} stocks across {sector_cnt} sectors, "
        f"{industry_cnt} industry groups, and {sub_cnt} sub-industries "
        f"({sub_matched:,}/{len(df):,} matched) in {time.time() - t0:.2f}s.",
        flush=True,
    )
    return df


def check_existing_wics_records(target_date: str) -> int:
    """Check how many WICS sector records already exist in Tinybird for target_date."""
    headers = {"Authorization": f"Bearer {TINYBIRD_TOKEN}"}
    params = {
        "q": (
            f"SELECT count() as cnt FROM {DATASOURCE_NAME} "
            f"WHERE date = '{target_date}' AND source = '{SOURCE_NAME}' FORMAT JSON"
        )
    }
    try:
        res = requests.get(
            f"{TINYBIRD_API_URL}/v0/sql",
            headers=headers,
            params=params,
            timeout=15,
        )
        if res.ok:
            data = res.json().get("data", [])
            if data:
                return int(data[0].get("cnt", 0))
    except Exception as e:
        print(
            f"⚠️ Failed to check existing WICS records in {DATASOURCE_NAME}: {e}",
            flush=True,
        )
    return 0


def ingest_daily_sectors(target_date_str: str | None = None, dry_run: bool = False):
    start_time = time.time()
    target_date = parse_target_date(target_date_str)

    print("=" * 60)
    print(f"🚀 Starting KRX Daily WICS Sector Ingestion to Tinybird ({target_date})")
    print("=" * 60)

    if not is_trading_date(target_date):
        print(
            f"ℹ️ Target date {target_date} is not a market trading day (holiday or weekend). Skipping ingestion.",
            flush=True,
        )
        return

    df = fetch_and_process_wics_sectors(target_date)

    if dry_run:
        print("🧪 [DRY RUN] Skipping Tinybird deletion and upload.")
        print(df.head(10).to_string(index=False))
        return

    existing_cnt = check_existing_wics_records(target_date)
    if existing_cnt > 0:
        print(
            f"⚠️ Found {existing_cnt:,} existing WICS records for {target_date}. "
            "Replacing idempotently...",
            flush=True,
        )
        delete_existing_records(
            tinybird.krx_daily_stock_sectors,
            DATASOURCE_NAME,
            f"date = '{target_date}' AND source = '{SOURCE_NAME}'",
        )

    session = create_retry_session(["POST"])
    upload_parquet_to_tinybird(DATASOURCE_NAME, df, session=session)

    total_elapsed = time.time() - start_time
    print("=" * 60)
    print(f"🎉 Daily WICS sector ingestion completed in ⏱️ {total_elapsed:.2f}s!")
    print("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Ingest daily WICS stock sector classifications (Levels 1-3) into Tinybird."
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Target date (YYYY-MM-DD or YYYYMMDD). Defaults to today.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Fetch and process WICS data without writing to Tinybird.",
    )
    args = parser.parse_args()

    ingest_daily_sectors(target_date_str=args.date, dry_run=args.dry_run)
