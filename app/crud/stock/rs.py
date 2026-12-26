from app.crud.stock import compute_breakout_metrics, get_latest_rs_date
from tinybird.client import tinybird


def get_rs_table_data(date_str: str | None = None) -> list[dict]:
    """RS 데이터를 Tinybird에서 조회하고 템플릿 렌더링에 맞게 반환합니다."""
    target_date = date_str or get_latest_rs_date()
    if not target_date:
        return []

    try:
        res = tinybird.all_rs_stocks.query({"target_date": target_date})
        if not res.get("data"):
            return []

        stocks = []
        for idx, row in enumerate(res["data"], start=1):
            breakout = compute_breakout_metrics(
                close=row.get("close"),
                amount=row.get("amount"),
                prev_high_52w=row.get("prev_high_52w"),
                prev_high_all_time=row.get("prev_high_all_time"),
            )
            stocks.append({
                "date": target_date,
                "name": row.get("name"),
                "code": row.get("code"),
                "market": row.get("market"),
                "changes_ratio": row.get("changes_ratio"),
                "changes": row.get("changes"),
                "marcap": row.get("marcap"),
                "amount": row.get("amount"),
                "rs_rank": idx,
                "close": breakout["close"],
                "rs": row.get("rs"),
                "rs_1m": row.get("rs_1m"),
                "rs_3m": row.get("rs_3m"),
                "rs_6m": row.get("rs_6m"),
                "rs_12m": row.get("rs_12m"),
                "prev_high_52w": breakout["prev_high_52w"],
                "prev_high_all_time": breakout["prev_high_all_time"],
                "is_52w_high": breakout["is_52w_high"],
                "is_all_time_high": breakout["is_all_time_high"],
                "pct_from_52w_high": breakout["pct_from_52w_high"],
                "pct_from_all_time_high": breakout["pct_from_all_time_high"],
            })
        return stocks
    except Exception as e:
        print(f"Tinybird query failed for all_rs_stocks: {e}")
        return []
