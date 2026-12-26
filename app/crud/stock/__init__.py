from typing import Any

from tinybird.client import tinybird


def get_latest_rs_date() -> str | None:
    """Tinybird에서 RS 데이터가 존재하는 최신 거래일(YYYY-MM-DD)을 조회합니다."""
    try:
        date_res = tinybird.latest_rs_date.query()
        if date_res.get("data") and len(date_res["data"]) > 0:
            return date_res["data"][0]["date"]
    except Exception as e:
        print(f"Tinybird query failed for latest date: {e}")
    return None


def compute_breakout_metrics(
    close: int | float | None,
    amount: int | float | None,
    prev_high_52w: int | float | None,
    prev_high_all_time: int | float | None,
) -> dict[str, Any]:
    """종가·거래대금·전일 기준 최고가로 신고가 돌파 플래그와 괴리율(%)을 일관되게 산출합니다."""
    close_val = int(close or 0)
    amount_val = int(amount or 0)
    high_52w = int(prev_high_52w or 0)
    high_ath = int(prev_high_all_time or 0)

    is_all_time_high = bool(amount_val > 0 and high_ath > 0 and close_val > high_ath)
    is_52w_high = bool(amount_val > 0 and high_52w > 0 and close_val > high_52w)
    pct_from_52w_high = ((close_val - high_52w) / high_52w * 100.0) if high_52w > 0 else 0.0
    pct_from_all_time_high = ((close_val - high_ath) / high_ath * 100.0) if high_ath > 0 else 0.0

    return {
        "close": close_val,
        "amount": amount_val,
        "prev_high_52w": high_52w,
        "prev_high_all_time": high_ath,
        "is_52w_high": is_52w_high,
        "is_all_time_high": is_all_time_high,
        "pct_from_52w_high": pct_from_52w_high,
        "pct_from_all_time_high": pct_from_all_time_high,
    }


def build_drawer_payload(stock: dict[str, Any]) -> dict[str, str]:
    """공통 종목 상세 드로어(open-stock-drawer 이벤트)에 전달할 문자열 페이로드를 생성합니다."""
    return {
        "name": str(stock.get("name") or ""),
        "code": str(stock.get("code") or ""),
        "market": str(stock.get("market") or ""),
        "close": str(stock.get("close") or 0),
        "changes_ratio": str(stock.get("changes_ratio") or 0),
        "marcap": str(stock.get("marcap") or 0),
        "amount": str(stock.get("amount") or 0),
        "rs": str(stock.get("rs") or 0),
        "rs_1m": str(stock.get("rs_1m") or 0),
        "rs_3m": str(stock.get("rs_3m") or 0),
        "rs_6m": str(stock.get("rs_6m") or 0),
        "rs_12m": str(stock.get("rs_12m") or 0),
        "prev_high_52w": str(stock.get("prev_high_52w") or 0),
        "prev_high_all_time": str(stock.get("prev_high_all_time") or 0),
        "is_52w_high": "true" if stock.get("is_52w_high") else "false",
        "is_all_time_high": "true" if stock.get("is_all_time_high") else "false",
        "pct_from_52w_high": f"{float(stock.get('pct_from_52w_high') or 0.0):.2f}",
        "pct_from_all_time_high": f"{float(stock.get('pct_from_all_time_high') or 0.0):.2f}",
    }
