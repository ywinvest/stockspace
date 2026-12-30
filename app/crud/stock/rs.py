from typing import Any

from app.crud.market import format_market_cap
from app.crud.stock import build_drawer_payload, compute_breakout_metrics, get_latest_rs_date
from tinybird.client import tinybird

RS_LEADER_MIN_SCORE = 80.0


def enrich_rs_leader_row(
    row: dict[str, Any], target_date: str, rs_rank: int
) -> dict[str, Any]:
    """Tinybird 원시 행을 RS 80+ 2단 대시보드 표시에 필요한 핵심 지표로 변환합니다."""
    changes = int(row.get("changes") or 0)
    changes_ratio = float(row.get("changes_ratio") or 0.0)
    marcap = int(row.get("marcap") or 0)

    rs = float(row.get("rs") or 0.0)
    rs_1m = float(row.get("rs_1m") or 0.0)
    rs_3m = float(row.get("rs_3m") or 0.0)
    rs_6m = float(row.get("rs_6m") or 0.0)
    rs_12m = float(row.get("rs_12m") or 0.0)

    is_rs_accelerating = bool(
        rs >= RS_LEADER_MIN_SCORE and rs_6m > 0 and rs_1m > rs_3m and rs_3m > rs_6m
    )

    breakout = compute_breakout_metrics(
        close=row.get("close"),
        amount=row.get("amount"),
        prev_high_52w=row.get("prev_high_52w"),
        prev_high_all_time=row.get("prev_high_all_time"),
    )
    raw_market = str(row.get("market") or "")
    display_market = "KOSPI" if "KOSPI" in raw_market else "KOSDAQ"

    item: dict[str, Any] = {
        "date": target_date,
        "rs_rank": rs_rank,
        "name": row.get("name") or "",
        "code": row.get("code") or "",
        "market": display_market,
        "close": breakout["close"],
        "changes": changes,
        "changes_ratio": changes_ratio,
        "marcap": marcap,
        "amount": breakout["amount"],
        "marcap_formatted": format_market_cap(marcap) if marcap > 0 else "-",
        "amount_formatted": format_market_cap(breakout["amount"]) if breakout["amount"] > 0 else "-",
        "rs": rs,
        "rs_1m": rs_1m,
        "rs_3m": rs_3m,
        "rs_6m": rs_6m,
        "rs_12m": rs_12m,
        "is_rs_accelerating": is_rs_accelerating,
        "prev_high_52w": breakout["prev_high_52w"],
        "prev_high_all_time": breakout["prev_high_all_time"],
        "is_52w_high": breakout["is_52w_high"],
        "is_all_time_high": breakout["is_all_time_high"],
        "pct_from_52w_high": breakout["pct_from_52w_high"],
        "pct_from_all_time_high": breakout["pct_from_all_time_high"],
    }
    item["drawer_payload"] = build_drawer_payload(item)
    return item


def build_rs_dashboard_context(
    target_date: str | None,
    raw_stocks: list[dict[str, Any]],
    *,
    is_no_data_date: bool = False,
    fallback_date: str | None = None,
) -> dict[str, Any]:
    """RS 2단 대시보드(컴팩트 요약 카드 + RS 80+ 종목 리스트) 렌더링 컨텍스트를 조립합니다."""
    if not target_date or not raw_stocks or is_no_data_date:
        return {
            "date": target_date or "",
            "stocks": [],
            "kpi": None,
            "is_no_data_date": True,
            "fallback_date": fallback_date,
        }

    stocks = [
        enrich_rs_leader_row(row, target_date, idx)
        for idx, row in enumerate(raw_stocks, start=1)
    ]

    rs80_count = len(stocks)
    accel_stocks = [s for s in stocks if s["is_rs_accelerating"]]
    rs_accel_count = len(accel_stocks)
    rs_accel_pct = round((rs_accel_count / rs80_count) * 100.0, 1) if rs80_count > 0 else 0.0

    kospi_rs80_count = sum(1 for s in stocks if s["market"] == "KOSPI")
    kosdaq_rs80_count = rs80_count - kospi_rs80_count
    kospi_accel_count = sum(1 for s in accel_stocks if s["market"] == "KOSPI")
    kosdaq_accel_count = rs_accel_count - kospi_accel_count

    return {
        "date": target_date,
        "stocks": stocks,
        "kpi": {
            "rs80_count": rs80_count,
            "rs_accel_count": rs_accel_count,
            "rs_accel_pct": rs_accel_pct,
            "kospi_rs80_count": kospi_rs80_count,
            "kosdaq_rs80_count": kosdaq_rs80_count,
            "kospi_accel_count": kospi_accel_count,
            "kosdaq_accel_count": kosdaq_accel_count,
        },
        "is_no_data_date": False,
        "fallback_date": None,
    }


def get_rs_dashboard_data(date_str: str | None = None) -> dict[str, Any]:
    """Tinybird에서 당일 RS 80+ 주도주 목록을 조회합니다."""
    from app.crud.date_state import resolve_missing_date_state

    target_date = date_str or get_latest_rs_date()
    if not target_date:
        _, fallback_date = resolve_missing_date_state(None)
        return build_rs_dashboard_context(
            None, [], is_no_data_date=True, fallback_date=fallback_date
        )

    raw_stocks: list[dict[str, Any]] = []
    try:
        res = tinybird.rs_leader_stocks.query(
            {"target_date": target_date, "min_rs": RS_LEADER_MIN_SCORE}
        )
        raw_stocks = res.get("data") or []
    except Exception as e:
        print(f"Tinybird query failed for rs_leader_stocks: {e}")

    if not raw_stocks:
        _, fallback_date = resolve_missing_date_state(target_date)
        return build_rs_dashboard_context(
            target_date, [], is_no_data_date=True, fallback_date=fallback_date
        )

    return build_rs_dashboard_context(target_date, raw_stocks)
