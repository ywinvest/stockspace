from typing import Any

from app.crud.market import format_market_cap
from app.crud.stock import build_drawer_payload, compute_breakout_metrics, get_latest_rs_date
from tinybird.client import tinybird

BREADTH_HISTORY_DAYS = 20


def enrich_new_high_row(row: dict[str, Any], target_date: str) -> dict[str, Any]:
    """Tinybird 원시 행을 신고가 대시보드 표시에 필요한 핵심 지표로 변환합니다."""
    changes = int(row.get("changes") or 0)
    changes_ratio = float(row.get("changes_ratio") or 0.0)
    marcap = int(row.get("marcap") or 0)

    rs = float(row.get("rs") or 0.0)
    rs_1m = float(row.get("rs_1m") or 0.0)
    rs_3m = float(row.get("rs_3m") or 0.0)
    rs_6m = float(row.get("rs_6m") or 0.0)
    rs_12m = float(row.get("rs_12m") or 0.0)

    breakout = compute_breakout_metrics(
        close=row.get("close"),
        amount=row.get("amount"),
        prev_high_52w=row.get("prev_high_52w"),
        prev_high_all_time=row.get("prev_high_all_time"),
    )
    is_all_time_high = breakout["is_all_time_high"]
    ref_high = breakout["prev_high_all_time"] if is_all_time_high else breakout["prev_high_52w"]
    ref_pct = breakout["pct_from_all_time_high"] if is_all_time_high else breakout["pct_from_52w_high"]

    item: dict[str, Any] = {
        "date": target_date,
        "name": row.get("name") or "",
        "code": row.get("code") or "",
        "market": row.get("market") or "",
        "close": breakout["close"],
        "changes": changes,
        "changes_ratio": changes_ratio,
        "marcap": marcap,
        "amount": breakout["amount"],
        "marcap_formatted": format_market_cap(marcap),
        "amount_formatted": format_market_cap(breakout["amount"]),
        "rs": rs,
        "rs_1m": rs_1m,
        "rs_3m": rs_3m,
        "rs_6m": rs_6m,
        "rs_12m": rs_12m,
        "prev_high_52w": breakout["prev_high_52w"],
        "prev_high_all_time": breakout["prev_high_all_time"],
        "is_52w_high": breakout["is_52w_high"],
        "is_all_time_high": is_all_time_high,
        "pct_from_52w_high": breakout["pct_from_52w_high"],
        "pct_from_all_time_high": breakout["pct_from_all_time_high"],
        "ref_high": ref_high,
        "ref_pct": ref_pct,
    }
    item["drawer_payload"] = build_drawer_payload(item)
    return item


def _normalize_breadth_history(history: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """최근 20거래일 신고가 브레드스 시계열을 프론트엔드 차트 연동용 구조로 정규화합니다."""
    normalized = []
    for item in history:
        date_val = str(item.get("date") or "")
        short_date = date_val[5:] if len(date_val) >= 10 else date_val
        normalized.append({
            "date": date_val,
            "short_date": short_date,
            "high_52w_count": int(item.get("high_52w_count") or 0),
            "ath_count": int(item.get("ath_count") or 0),
            "kospi_52w_count": int(item.get("kospi_52w_count") or 0),
            "kosdaq_52w_count": int(item.get("kosdaq_52w_count") or 0),
            "kospi_ath_count": int(item.get("kospi_ath_count") or 0),
            "kosdaq_ath_count": int(item.get("kosdaq_ath_count") or 0),
        })
    return normalized


def build_new_highs_dashboard_context(
    target_date: str | None,
    raw_stocks: list[dict[str, Any]],
    raw_history: list[dict[str, Any]],
    *,
    is_no_data_date: bool = False,
    fallback_date: str | None = None,
) -> dict[str, Any]:
    """신고가 대시보드(통합 20거래일 추이 카드 + 종목 리스트) 렌더링 컨텍스트를 조립합니다."""
    if not target_date or is_no_data_date:
        return {
            "date": target_date or "",
            "stocks": [],
            "counts": {"high_52w": 0, "ath": 0},
            "kpi": None,
            "breadth_history": [],
            "is_no_data_date": True,
            "fallback_date": fallback_date,
        }

    enriched = [enrich_new_high_row(row, target_date) for row in raw_stocks]
    stocks = [s for s in enriched if s["is_52w_high"] or s["is_all_time_high"]]
    stocks.sort(key=lambda s: (s["amount"], s["rs"]), reverse=True)

    high_52w_stocks = [s for s in stocks if s["is_52w_high"]]
    ath_stocks = [s for s in stocks if s["is_all_time_high"]]

    high_52w_count = len(high_52w_stocks)
    ath_count = len(ath_stocks)
    kospi_52w_count = sum(1 for s in high_52w_stocks if s["market"] == "KOSPI")
    kosdaq_52w_count = high_52w_count - kospi_52w_count
    kospi_ath_count = sum(1 for s in ath_stocks if s["market"] == "KOSPI")
    kosdaq_ath_count = ath_count - kospi_ath_count

    history = _normalize_breadth_history(raw_history)
    prev_day_52w_delta = (
        history[-1]["high_52w_count"] - history[-2]["high_52w_count"]
        if len(history) >= 2
        else None
    )

    return {
        "date": target_date,
        "stocks": stocks,
        "counts": {
            "high_52w": high_52w_count,
            "ath": ath_count,
        },
        "kpi": {
            "high_52w_count": high_52w_count,
            "prev_day_52w_delta": prev_day_52w_delta,
            "ath_count": ath_count,
            "kospi_52w_count": kospi_52w_count,
            "kosdaq_52w_count": kosdaq_52w_count,
            "kospi_ath_count": kospi_ath_count,
            "kosdaq_ath_count": kosdaq_ath_count,
        },
        "breadth_history": history,
        "is_no_data_date": False,
        "fallback_date": None,
    }


def get_new_highs_dashboard_data(date_str: str | None = None) -> dict[str, Any]:
    """Tinybird에서 신고가 돌파 종목과 최근 20거래일 브레드스 추이를 조회합니다."""
    from app.crud.date_state import resolve_missing_date_state

    target_date = date_str or get_latest_rs_date()
    if not target_date:
        _, fallback_date = resolve_missing_date_state(None)
        return build_new_highs_dashboard_context(
            None, [], [], is_no_data_date=True, fallback_date=fallback_date
        )

    raw_stocks: list[dict[str, Any]] = []
    raw_history: list[dict[str, Any]] = []

    try:
        res = tinybird.new_high_stocks.query({"target_date": target_date})
        raw_stocks = res.get("data") or []
    except Exception as e:
        print(f"Tinybird query failed for new_high_stocks: {e}")

    if not raw_stocks:
        is_no_data_date, fallback_date = resolve_missing_date_state(target_date)
        if is_no_data_date:
            return build_new_highs_dashboard_context(
                target_date, [], [], is_no_data_date=True, fallback_date=fallback_date
            )

    try:
        hist_res = tinybird.new_high_breadth_history.query(
            {"target_date": target_date, "days": BREADTH_HISTORY_DAYS}
        )
        raw_history = hist_res.get("data") or []
    except Exception as e:
        print(f"Tinybird query failed for new_high_breadth_history: {e}")

    return build_new_highs_dashboard_context(target_date, raw_stocks, raw_history)
