import os
import sys
import time
import socket
import argparse
import tempfile
import concurrent.futures
from datetime import datetime, timedelta
import pandas as pd
import requests
from dotenv import load_dotenv

# Set default socket timeout for network requests (e.g. Naver Finance API)
socket.setdefaulttimeout(10)

# Add project root to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

from http_utils import create_retry_session
from tinybird.client import tinybird
from date_utils import parse_target_date, is_trading_date
from tinybird_utils import (
    delete_existing_records,
    upload_parquet_to_tinybird,
)
import FinanceDataReader as fdr
import rs

TINYBIRD_TOKEN = os.getenv("TINYBIRD_TOKEN")
TINYBIRD_API_URL = (os.getenv("TINYBIRD_API_URL") or "https://api.ap-east-1.aws.tinybird.co").rstrip("/")
DATASOURCE_NAME = "krx_daily_adjusted_stocks"


def query_tinybird(query: str, session: requests.Session | None = None) -> list[dict]:
    """Execute SQL query against Tinybird and return list of result dicts."""
    headers = {"Authorization": f"Bearer {TINYBIRD_TOKEN}"}
    sess = session or requests
    try:
        res = sess.get(
            f"{TINYBIRD_API_URL}/v0/sql",
            headers=headers,
            params={"q": f"{query} FORMAT JSON"},
            timeout=30,
        )
        if res.ok:
            return res.json().get("data", [])
        else:
            print(f"⚠️ Tinybird query error ({res.status_code}): {res.text}", flush=True)
    except Exception as e:
        print(f"⚠️ Query exception: {e}", flush=True)
    return []


def detect_price_discrepancies(target_date: str) -> list[dict]:
    """
    Detect tickers with price discrepancies on target_date:
    1) Corporate actions (splits, reductions) where today's close diverges from prev_close * (1 + change) by >5%
    2) Extreme price changes exceeding KRX price limit (±35%)
    """
    print(f"🔍 Scanning for price discrepancies on {target_date}...", flush=True)
    query = f"""
        SELECT 
            code, 
            toString(date) as date_str, 
            close, 
            prev_close, 
            change, 
            abs(close - prev_close * (1 + change)) / prev_close as diff_ratio 
        FROM (
            SELECT 
                code, 
                date, 
                close, 
                lagInFrame(close, 1) OVER (PARTITION BY code ORDER BY date ASC) as prev_close, 
                change 
            FROM {DATASOURCE_NAME} 
            WHERE date >= subtractDays(toDate('{target_date}'), 10) AND date <= toDate('{target_date}')
        )
        WHERE date = toDate('{target_date}')
          AND prev_close > 0
          AND (diff_ratio > 0.05 OR change > 0.35 OR change < -0.35)
        ORDER BY diff_ratio DESC
    """
    rows = query_tinybird(query)
    if not rows:
        print(f"✅ No price discrepancies detected on {target_date}.", flush=True)
        return []

    print(f"⚠️ Found {len(rows)} ticker(s) with price discrepancies on {target_date}:", flush=True)
    unique_tickers = {}
    for r in rows:
        code = r["code"]
        date_display = r.get("date_str") or r.get("date")
        r["date"] = date_display
        if code not in unique_tickers:
            unique_tickers[code] = r
        diff_info = f", Discrepancy {float(r.get('diff_ratio', 0))*100:.1f}%" if "diff_ratio" in r else ""
        print(
            f"  - [{code}] {date_display}: Close {r['close']:,}, Change {float(r['change'])*100:+.2f}%{diff_info}",
            flush=True,
        )

    return list(unique_tickers.values())


def get_ticker_start_date(code: str, session: requests.Session | None = None) -> str:
    """Fetch earliest recorded date for ticker in Tinybird (defaults to 2024-01-01)."""
    query = f"""
        SELECT 
            toString(min(date)) as min_date,
            count() as cnt
        FROM {DATASOURCE_NAME}
        WHERE code = '{code}'
    """
    rows = query_tinybird(query, session=session)
    if rows and rows[0].get("cnt", 0) > 0 and rows[0].get("min_date"):
        return rows[0]["min_date"]
    return "2024-01-01"


def fetch_existing_rs_scores(
    code: str, start_date: str, session: requests.Session | None = None
) -> pd.DataFrame:
    """Fetch existing Relative Strength scores to preserve them during historical backfill."""
    query = f"""
        SELECT 
            toString(date) as date, 
            rs, 
            rs_1m, 
            rs_3m, 
            rs_6m, 
            rs_12m 
        FROM {DATASOURCE_NAME}
        WHERE code = '{code}' AND date >= '{start_date}'
    """
    rows = query_tinybird(query, session=session)
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def build_batch_delete_condition(items: list[tuple[str, str]]) -> str:
    """Build a single ClickHouse WHERE condition for deleting multiple (code, start_date) ranges."""
    clauses = []
    for code, start_date in items:
        safe_code = str(code).replace("'", "''")
        safe_start = str(start_date).replace("'", "''")
        clauses.append(f"(code = '{safe_code}' AND date >= '{safe_start}')")
    return " OR ".join(clauses)


def delete_ticker_records(code: str, start_date: str):
    """Delete existing historical records for code on/after start_date."""
    delete_existing_records(
        tinybird.krx_daily_adjusted_stocks,
        DATASOURCE_NAME,
        build_batch_delete_condition([(code, start_date)]),
    )


def format_for_tinybird(df: pd.DataFrame, code: str) -> pd.DataFrame:
    """Format DataFrame to match Tinybird krx_daily_adjusted_stocks schema."""
    df_formatted = df.rename(
        columns={
            "Date": "date",
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume",
            "Change": "change",
            "RS": "rs",
            "RS_1M": "rs_1m",
            "RS_3M": "rs_3m",
            "RS_6M": "rs_6m",
            "RS_12M": "rs_12m",
            "MA5": "ma5",
            "MA10": "ma10",
            "MA20": "ma20",
            "MA60": "ma60",
            "MA120": "ma120",
            "MA240": "ma240",
            "Prev_High_52W": "prev_high_52w",
            "Prev_High_All_Time": "prev_high_all_time",
            "Prev_Low_52W": "prev_low_52w",
            "Prev_Low_All_Time": "prev_low_all_time",
            "Volume_MA5": "volume_ma5",
            "Volume_MA10": "volume_ma10",
            "Volume_MA20": "volume_ma20",
            "Volume_MA60": "volume_ma60",
            "Volume_MA120": "volume_ma120",
            "Volume_MA240": "volume_ma240",
        }
    )

    df_formatted["code"] = code
    df_formatted = df_formatted.replace([float("inf"), float("-inf")], 0.0).fillna(0.0)

    # Convert date to string YYYY-MM-DD
    if pd.api.types.is_datetime64_any_dtype(df_formatted["date"]):
        df_formatted["date"] = df_formatted["date"].dt.strftime("%Y-%m-%d")

    # Cast integer columns (Int32, Int64)
    int32_columns = [
        "open",
        "high",
        "low",
        "close",
        "prev_high_52w",
        "prev_high_all_time",
        "prev_low_52w",
        "prev_low_all_time",
    ]
    for col in int32_columns:
        df_formatted[col] = df_formatted[col].astype("int32")

    int64_columns = [
        "volume",
        "volume_ma5",
        "volume_ma10",
        "volume_ma20",
        "volume_ma60",
        "volume_ma120",
        "volume_ma240",
    ]
    for col in int64_columns:
        df_formatted[col] = df_formatted[col].astype("int64")

    # Cast float32 columns
    float32_columns = [
        "change",
        "rs",
        "rs_1m",
        "rs_3m",
        "rs_6m",
        "rs_12m",
        "ma5",
        "ma10",
        "ma20",
        "ma60",
        "ma120",
        "ma240",
    ]
    for col in float32_columns:
        df_formatted[col] = df_formatted[col].astype("float32")

    df_formatted["code"] = df_formatted["code"].astype(str)

    final_cols = [
        "date",
        "code",
        "open",
        "high",
        "low",
        "close",
        "volume",
        "change",
        "rs",
        "rs_1m",
        "rs_3m",
        "rs_6m",
        "rs_12m",
        "ma5",
        "ma10",
        "ma20",
        "ma60",
        "ma120",
        "ma240",
        "prev_high_52w",
        "prev_high_all_time",
        "prev_low_52w",
        "prev_low_all_time",
        "volume_ma5",
        "volume_ma10",
        "volume_ma20",
        "volume_ma60",
        "volume_ma120",
        "volume_ma240",
    ]
    return df_formatted[final_cols]


def prepare_ticker_backfill(
    code: str,
    query_session: requests.Session | None = None,
) -> tuple[str, str, pd.DataFrame] | None:
    """
    Fetch historical adjusted prices from FDR, compute indicators, merge retained RS scores,
    and format the DataFrame for Tinybird without performing any write operations.
    Safe to run concurrently across multiple threads.
    """
    # 1. Determine effective start date in Tinybird
    effective_start = get_ticker_start_date(code, session=query_session)

    print(f"\n⚡ [{code}] Preparing historical adjusted prices from {effective_start}...", flush=True)

    # 2. Fetch existing RS scores before deleting to preserve them
    existing_rs_df = fetch_existing_rs_scores(code, effective_start, session=query_session)
    if not existing_rs_df.empty:
        print(f"  -> Retained {len(existing_rs_df):,} existing RS scores for [{code}].", flush=True)

    # 3. Fetch full adjusted price history from FDR so Prev_High_All_Time, Prev_High_52W, MAs, and 12M return are fully calculated
    try:
        df = fdr.DataReader(code)
    except Exception as e:
        print(f"❌ Failed to fetch FDR data for [{code}]: {e}", flush=True)
        return None

    if df is None or df.empty:
        print(f"⚠️ No data returned from FDR for [{code}].", flush=True)
        return None

    # 4. Calculate return indicators, Moving Averages, and Highs
    df = rs.calculate_indicators(df)
    df["MA5"] = df["Close"].rolling(5).mean()
    df["MA10"] = df["Close"].rolling(10).mean()
    df["MA20"] = df["Close"].rolling(20).mean()
    df["MA60"] = df["Close"].rolling(60).mean()
    df["MA120"] = df["Close"].rolling(120).mean()
    df["MA240"] = df["Close"].rolling(240).mean()
    for w in (5, 10, 20, 60, 120, 240):
        df[f"Volume_MA{w}"] = df["Volume"].rolling(w).mean().round()
    df["Prev_High_52W"] = df["High"].shift(1).rolling(window="364D", min_periods=1).max()
    df["Prev_High_All_Time"] = df["High"].shift(1).cummax()
    valid_low = df["Low"].where(df["Low"] > 0)
    df["Prev_Low_52W"] = valid_low.shift(1).rolling(window="364D", min_periods=1).min()
    df["Prev_Low_All_Time"] = valid_low.shift(1).cummin().ffill()

    df = df.reset_index()
    if "Date" not in df.columns and "index" in df.columns:
        df = df.rename(columns={"index": "Date"})

    # Filter to effective_start
    df["date_str"] = df["Date"].dt.strftime("%Y-%m-%d")
    df = df[df["date_str"] >= effective_start].copy()
    if df.empty:
        print(f"⚠️ No rows remaining after date filter for [{code}].", flush=True)
        return None

    # 5. Merge retained RS scores if available
    if not existing_rs_df.empty:
        rs_merge_cols = existing_rs_df.rename(columns={"date": "date_str"})
        df = df.merge(rs_merge_cols, on="date_str", how="left")
    else:
        for col in ["rs", "rs_1m", "rs_3m", "rs_6m", "rs_12m"]:
            df[col] = 0.0

    df["Date"] = df["date_str"]
    df = df.drop(columns=["date_str"], errors="ignore")

    # 6. Format schema
    df_db = format_for_tinybird(df, code)
    print(f"  -> Prepared {len(df_db):,} rows for [{code}] (from {effective_start}).", flush=True)
    return code, effective_start, df_db


def backfill_ticker_history(
    code: str,
    dry_run: bool = False,
    session: requests.Session | None = None,
) -> int:
    """
    Backfills a single ticker's historical adjusted prices, MAs, and returns.
    Preserves existing cross-sectional RS scores from Tinybird where available.
    """
    prepared = prepare_ticker_backfill(code)
    if prepared is None:
        return 0

    _, effective_start, df_db = prepared

    if dry_run:
        print(f"🔍 [DRY RUN] [{code}] Would backfill {len(df_db):,} rows from {effective_start}.", flush=True)
        print(df_db[["date", "code", "close", "change", "ma5", "rs", "prev_high_52w", "prev_high_all_time"]].head(2), flush=True)
        print("  ...", flush=True)
        print(df_db[["date", "code", "close", "change", "ma5", "rs", "prev_high_52w", "prev_high_all_time"]].tail(2), flush=True)
        return len(df_db)

    # Delete outdated historical records in Tinybird
    delete_ticker_records(code, effective_start)

    # Upload fresh Parquet file
    sess = session or create_retry_session(allowed_methods=["POST"], status_forcelist=[429])
    success = upload_parquet_to_tinybird(DATASOURCE_NAME, df_db, sess)
    if success:
        print(f"✅ [{code}] Successfully backfilled {len(df_db):,} historical rows.", flush=True)
        return len(df_db)
    return 0


def backfill_daily_discrepancies(
    target_date: str,
    dry_run: bool = False,
    workers: int = 5,
    delete_chunk_size: int = 30,
    upload_batch_size: int = 250000,
) -> int:
    """
    Scans for price discrepancies on target_date and backfills history for affected tickers.
    Fetches and calculates indicators in parallel, then performs batched sequential deletes
    and batched Parquet uploads to respect Tinybird's concurrent delete job limit (1) and
    avoid HTTP 429 rate limits.
    """
    if not is_trading_date(target_date):
        print(
            f"ℹ️ Target date {target_date} is not a market trading day (holiday or weekend). Skipping backfill.",
            flush=True,
        )
        return 0

    discrepancies = detect_price_discrepancies(target_date)
    target_codes = list(dict.fromkeys([d["code"] for d in discrepancies]))

    if not target_codes:
        print(f"ℹ️ No discrepancies found for {target_date}. Nothing to backfill.", flush=True)
        return 0

    print(f"\n📋 Discrepant Tickers to Backfill ({len(target_codes)}): {target_codes}", flush=True)
    t0 = time.time()

    # Phase 1: Parallel fetch & indicator computation (read-only against Tinybird)
    query_session = create_retry_session(
        allowed_methods=["GET"],
        status_forcelist=[429, 500, 502, 503, 504],
    )
    prepared_items: list[tuple[str, str, pd.DataFrame]] = []
    failed_codes: list[str] = []

    if len(target_codes) == 1:
        res = prepare_ticker_backfill(target_codes[0], query_session=query_session)
        if res is not None:
            prepared_items.append(res)
        else:
            failed_codes.append(target_codes[0])
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
            future_to_code = {
                executor.submit(
                    prepare_ticker_backfill,
                    code,
                    query_session,
                ): code
                for code in target_codes
            }
            for future in concurrent.futures.as_completed(future_to_code):
                code = future_to_code[future]
                try:
                    res = future.result()
                    if res is not None:
                        prepared_items.append(res)
                    else:
                        failed_codes.append(code)
                except Exception as e:
                    print(f"❌ Error preparing [{code}]: {e}", flush=True)
                    failed_codes.append(code)

    if failed_codes:
        print(f"⚠️ Skipped/failed tickers during preparation ({len(failed_codes)}): {failed_codes}", flush=True)

    if not prepared_items:
        print("⚠️ No ticker data prepared for backfill. Skipping Tinybird writes.", flush=True)
        return 0

    # Keep deterministic ordering matching target_codes
    order_map = {code: idx for idx, code in enumerate(target_codes)}
    prepared_items.sort(key=lambda item: order_map.get(item[0], len(target_codes)))

    total_rows = sum(len(df_db) for _, _, df_db in prepared_items)

    if dry_run:
        for code, effective_start, df_db in prepared_items:
            print(f"🔍 [DRY RUN] [{code}] Would backfill {len(df_db):,} rows from {effective_start}.", flush=True)
            print(
                df_db[["date", "code", "close", "change", "ma5", "rs", "prev_high_52w", "prev_high_all_time"]].head(2),
                flush=True,
            )
            print("  ...", flush=True)
            print(
                df_db[["date", "code", "close", "change", "ma5", "rs", "prev_high_52w", "prev_high_all_time"]].tail(2),
                flush=True,
            )
        delete_cond_preview = build_batch_delete_condition(
            [(code, start_date) for code, start_date, _ in prepared_items[:delete_chunk_size]]
        )
        print(f"\n🔍 [DRY RUN] Batch delete condition preview: {delete_cond_preview}", flush=True)
        elapsed = time.time() - t0
        print("\n" + "=" * 60, flush=True)
        print(
            f"🎉 [DRY RUN] Backfill Complete! Prepared {len(prepared_items)}/{len(target_codes)} ticker(s), "
            f"{total_rows:,} rows in {elapsed:.2f}s.",
            flush=True,
        )
        print("=" * 60, flush=True)
        return total_rows

    # Phase 2: Sequential batch delete (respects Tinybird max 1 concurrent delete job limit)
    print(
        f"\n🗑️ Executing batched delete for {len(prepared_items)} ticker(s) "
        f"(chunk size: {delete_chunk_size})...",
        flush=True,
    )
    for i in range(0, len(prepared_items), delete_chunk_size):
        chunk = prepared_items[i : i + delete_chunk_size]
        delete_condition = build_batch_delete_condition(
            [(code, start_date) for code, start_date, _ in chunk]
        )
        delete_existing_records(
            tinybird.krx_daily_adjusted_stocks,
            DATASOURCE_NAME,
            delete_condition,
        )

    # Phase 3: Batched Parquet upload (avoids concurrent 429 rate limits)
    combined_df = pd.concat([df_db for _, _, df_db in prepared_items], ignore_index=True)
    upload_session = create_retry_session(allowed_methods=["POST"], status_forcelist=[429])

    print(
        f"\n📤 Uploading {len(combined_df):,} combined rows for {len(prepared_items)} ticker(s) "
        f"in batches of {upload_batch_size:,}...",
        flush=True,
    )
    total_uploaded = 0
    for i in range(0, len(combined_df), upload_batch_size):
        batch = combined_df.iloc[i : i + upload_batch_size]
        upload_parquet_to_tinybird(DATASOURCE_NAME, batch, upload_session)
        total_uploaded += len(batch)

    elapsed = time.time() - t0
    print("\n" + "=" * 60, flush=True)
    print(
        f"🎉 Backfill Complete! Processed {len(prepared_items)}/{len(target_codes)} ticker(s), "
        f"{total_uploaded:,} rows in {elapsed:.2f}s.",
        flush=True,
    )
    print("=" * 60, flush=True)
    return total_uploaded


def main():
    parser = argparse.ArgumentParser(
        description="Detect and backfill KRX adjusted stock price discrepancies for a target date."
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Target date (YYYYMMDD or YYYY-MM-DD). Defaults to today.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview changes without deleting or modifying Tinybird data.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=5,
        help="Number of parallel workers for multi-ticker backfill (default: 5)",
    )

    args = parser.parse_args()

    target_date = parse_target_date(args.date)

    print("=" * 60, flush=True)
    print(f"🛠️ Starting KRX Adjusted Stocks Discrepancy Backfill ({target_date})", flush=True)
    print("=" * 60, flush=True)

    backfill_daily_discrepancies(
        target_date=target_date, dry_run=args.dry_run, workers=args.workers
    )


if __name__ == "__main__":
    main()
