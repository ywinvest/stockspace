import market
from tinybird.client import tinybird

SIGNAL_MAP = {
    "green": "양호🟢",
    "yellow": "주의🟡",
    "red": "경고🔴",
}


def get_market_status(market_name: str, date_str: str | None = None) -> dict:
    """특정 시장(KOSPI/KOSDAQ)의 기준일(또는 최신) 지수 및 전일 대비 신호 변화를 계산합니다."""
    try:
        params: dict = {"market_name": market_name, "limit": 2}
        if date_str:
            params["target_date"] = date_str
        res = tinybird.latest_market_indices.query(params)
        data = res.get("data", [])
        if len(data) < 2:
            return {"status_msg": "데이터 부족", "change": 0.0, "close": 0.0, "signal": "red", "signal_text": "오류", "date": None}

        today_market = data[0]
        yesterday_market = data[1]

        today_ma5_up = today_market["close"] > today_market["ma5"]
        today_ma20_up = today_market["close"] > today_market["ma20"]
        today_signal_raw = market.get_signal(
            today_ma20_up, today_market["adx"], bool(today_market["di"]), today_ma5_up
        )

        yesterday_ma5_up = yesterday_market["close"] > yesterday_market["ma5"]
        yesterday_ma20_up = yesterday_market["close"] > yesterday_market["ma20"]
        yesterday_signal_raw = market.get_signal(
            yesterday_ma20_up, yesterday_market["adx"], bool(yesterday_market["di"]), yesterday_ma5_up
        )

        today_signal_text = SIGNAL_MAP[today_signal_raw]
        yesterday_signal_text = SIGNAL_MAP[yesterday_signal_raw]

        if today_signal_text == yesterday_signal_text:
            status_msg = f"{today_signal_text} 유지"
        else:
            status_msg = f"{yesterday_signal_text} ➡ {today_signal_text} 전환"

        return {
            "status_msg": status_msg,
            "change": today_market["change"],
            "close": today_market["close"],
            "signal": today_signal_raw,
            "signal_text": today_signal_text,
            "date": today_market.get("date"),
        }
    except Exception as e:
        return {"status_msg": f"오류: {e}", "change": 0.0, "close": 0.0, "signal": "red", "signal_text": "실패", "date": None}


def format_market_cap(marcap: int | float | None) -> str:
    """시가총액/거래대금을 조·억 단위 문자열로 변환합니다."""
    if marcap is None or marcap == 0:
        return "정보없음"
    if marcap >= 1e12:
        return f"{marcap / 1e12:.1f}조"
    return f"{marcap / 1e8:.0f}억"


def _fetch_market_top5_rs(latest_date: str, market_name: str) -> list[dict]:
    """특정 시장의 RS 상위 5개 종목을 조회하고 포맷팅합니다."""
    from app.crud.stock import compute_breakout_metrics

    items: list[dict] = []
    try:
        res = tinybird.top_rs_stocks.query({"target_date": latest_date, "market_name": market_name})
        if res.get("data"):
            best_row = max(res["data"], key=lambda x: x["changes_ratio"])
            for row in res["data"]:
                breakout = compute_breakout_metrics(
                    close=row.get("close"),
                    amount=row.get("amount"),
                    prev_high_52w=row.get("prev_high_52w"),
                    prev_high_all_time=row.get("prev_high_all_time"),
                )
                items.append({
                    "name": row["name"],
                    "code": row["code"],
                    "close": breakout["close"],
                    "changes_ratio": row["changes_ratio"],
                    "marcap_formatted": format_market_cap(row["marcap"]),
                    "amount_formatted": format_market_cap(row["amount"]),
                    "rs": row["rs"],
                    "prev_high_52w": breakout["prev_high_52w"],
                    "prev_high_all_time": breakout["prev_high_all_time"],
                    "is_52w_high": breakout["is_52w_high"],
                    "is_all_time_high": breakout["is_all_time_high"],
                    "is_top_gainer": row == best_row,
                })
    except Exception as e:
        print(f"Tinybird query failed for {market_name} top 5: {e}")
    return items


def get_market_dashboard_data(date_str: str | None = None) -> dict:
    """시장 대시보드(partials/market_status.html)에 필요한 전체 컨텍스트 데이터를 반환합니다."""
    from app.crud.stock import get_latest_rs_date

    kospi = get_market_status("KOSPI", date_str=date_str)
    kosdaq = get_market_status("KOSDAQ", date_str=date_str)

    effective_date = kospi.get("date") or kosdaq.get("date") or date_str or get_latest_rs_date()

    if effective_date:
        kospi_rs_top5_list = _fetch_market_top5_rs(effective_date, "KOSPI")
        kosdaq_rs_top5_list = _fetch_market_top5_rs(effective_date, "KOSDAQ")
    else:
        effective_date = "2026-06-28 (Mock Data)"
        kospi_rs_top5_list = [
            {"name": "삼성전자", "code": "005930", "close": 84500, "changes_ratio": 2.5, "marcap_formatted": "500조", "amount_formatted": "1.5조", "rs": 98.5, "is_52w_high": True, "is_all_time_high": False, "is_top_gainer": False},
            {"name": "SK하이닉스", "code": "000660", "close": 235000, "changes_ratio": 5.2, "marcap_formatted": "120조", "amount_formatted": "2.1조", "rs": 97.2, "is_52w_high": True, "is_all_time_high": True, "is_top_gainer": True},
            {"name": "현대차", "code": "005380", "close": 285000, "changes_ratio": -1.2, "marcap_formatted": "50조", "amount_formatted": "3000억", "rs": 95.1, "is_52w_high": False, "is_all_time_high": False, "is_top_gainer": False},
            {"name": "NAVER", "code": "035420", "close": 172000, "changes_ratio": 0.5, "marcap_formatted": "30조", "amount_formatted": "1500억", "rs": 93.4, "is_52w_high": False, "is_all_time_high": False, "is_top_gainer": False},
            {"name": "카카오", "code": "035720", "close": 42000, "changes_ratio": -0.8, "marcap_formatted": "25조", "amount_formatted": "1200억", "rs": 92.0, "is_52w_high": False, "is_all_time_high": False, "is_top_gainer": False},
        ]
        kosdaq_rs_top5_list = [
            {"name": "에코프로비엠", "code": "247540", "close": 195000, "changes_ratio": 8.5, "marcap_formatted": "30조", "amount_formatted": "8000억", "rs": 99.1, "is_52w_high": True, "is_all_time_high": True, "is_top_gainer": True},
            {"name": "에코프로", "code": "086520", "close": 95000, "changes_ratio": 4.2, "marcap_formatted": "25조", "amount_formatted": "5000억", "rs": 98.4, "is_52w_high": True, "is_all_time_high": False, "is_top_gainer": False},
            {"name": "셀트리온헬스케어", "code": "091990", "close": 68000, "changes_ratio": -2.1, "marcap_formatted": "15조", "amount_formatted": "2000억", "rs": 96.5, "is_52w_high": False, "is_all_time_high": False, "is_top_gainer": False},
            {"name": "포스코DX", "code": "022100", "close": 38000, "changes_ratio": 1.5, "marcap_formatted": "10조", "amount_formatted": "3500억", "rs": 95.2, "is_52w_high": False, "is_all_time_high": False, "is_top_gainer": False},
            {"name": "엘앤에프", "code": "066970", "close": 150000, "changes_ratio": -0.5, "marcap_formatted": "8조", "amount_formatted": "1000억", "rs": 94.8, "is_52w_high": False, "is_all_time_high": False, "is_top_gainer": False},
        ]

    return {
        "kospi": kospi,
        "kosdaq": kosdaq,
        "kospi_rs_top5": kospi_rs_top5_list,
        "kosdaq_rs_top5": kosdaq_rs_top5_list,
        "latest_date": effective_date,
    }


RANKING_TABS: list[dict[str, str]] = [
    {"key": "rs", "label": "RS"},
    {"key": "amount", "label": "거래대금"},
    {"key": "gainers", "label": "상승"},
    {"key": "losers", "label": "하락"},
    {"key": "volume", "label": "거래량"},
    {"key": "marcap", "label": "시가총액"},
]
VALID_RANKING_TABS: set[str] = {item["key"] for item in RANKING_TABS}

RANKING_MARKETS: list[dict[str, str]] = [
    {"key": "ALL", "label": "전체"},
    {"key": "KOSPI", "label": "코스피"},
    {"key": "KOSDAQ", "label": "코스닥"},
]
VALID_RANKING_MARKETS: set[str] = {item["key"] for item in RANKING_MARKETS}


def normalize_ranking_params(
    tab: str | None = None, market_name: str | None = None
) -> tuple[str, str]:
    """허용되지 않은 랭킹 기준 탭/시장 파라미터를 기본값(rs, ALL)으로 정규화합니다."""
    normalized_tab = (tab or "rs").strip().lower()
    if normalized_tab not in VALID_RANKING_TABS:
        normalized_tab = "rs"

    normalized_market = (market_name or "ALL").strip().upper()
    if normalized_market not in VALID_RANKING_MARKETS:
        normalized_market = "ALL"

    return normalized_tab, normalized_market


def format_volume(volume: int | float | None) -> str:
    """거래량을 만/억 주 단위로 간략하게 포맷팅합니다."""
    if not volume:
        return "-"
    vol = int(volume)
    if vol >= 100_000_000:
        return f"{vol / 100_000_000:.1f}억"
    if vol >= 10_000_000:
        return f"{vol / 10_000:,.0f}만"
    if vol >= 10_000:
        return f"{vol / 10_000:.1f}만"
    return f"{vol:,}"


def get_market_ranking_data(
    date_str: str | None = None,
    tab: str | None = None,
    market_name: str | None = None,
    limit: int = 50,
) -> dict:
    """시장 랭킹(partials/market/ranking_table.html)에 필요한 Top N 종목 데이터를 조회합니다."""
    from app.crud.stock import (
        build_drawer_payload,
        compute_breakout_metrics,
        get_latest_rs_date,
    )

    safe_tab, safe_market = normalize_ranking_params(tab, market_name)
    effective_date = date_str or get_latest_rs_date()

    stocks: list[dict] = []
    if effective_date:
        try:
            res = tinybird.market_ranking_stocks.query(
                {
                    "target_date": effective_date,
                    "metric": safe_tab,
                    "market_name": safe_market,
                    "limit": limit,
                }
            )
            for idx, row in enumerate(res.get("data", []), start=1):
                breakout = compute_breakout_metrics(
                    close=row.get("close"),
                    amount=row.get("amount"),
                    prev_high_52w=row.get("prev_high_52w"),
                    prev_high_all_time=row.get("prev_high_all_time"),
                )
                raw_market = str(row.get("market") or "")
                display_market = "KOSPI" if "KOSPI" in raw_market else "KOSDAQ"
                marcap_val = int(row.get("marcap") or 0)
                amount_val = breakout["amount"]
                volume_val = int(row.get("volume") or 0)
                rs_val = float(row.get("rs") or 0.0)

                item = {
                    "rank": idx,
                    "name": row.get("name") or "",
                    "code": row.get("code") or "",
                    "market": display_market,
                    "close": breakout["close"],
                    "volume": volume_val,
                    "volume_formatted": format_volume(volume_val),
                    "changes": int(row.get("changes") or 0),
                    "changes_ratio": float(row.get("changes_ratio") or 0.0),
                    "marcap": marcap_val,
                    "marcap_formatted": format_market_cap(marcap_val) if marcap_val > 0 else "-",
                    "amount": amount_val,
                    "amount_formatted": format_market_cap(amount_val) if amount_val > 0 else "-",
                    "rs": rs_val,
                    "rs_1m": float(row.get("rs_1m") or 0.0),
                    "rs_3m": float(row.get("rs_3m") or 0.0),
                    "rs_6m": float(row.get("rs_6m") or 0.0),
                    "rs_12m": float(row.get("rs_12m") or 0.0),
                    "prev_high_52w": breakout["prev_high_52w"],
                    "prev_high_all_time": breakout["prev_high_all_time"],
                    "is_52w_high": breakout["is_52w_high"],
                    "is_all_time_high": breakout["is_all_time_high"],
                    "pct_from_52w_high": breakout["pct_from_52w_high"],
                    "pct_from_all_time_high": breakout["pct_from_all_time_high"],
                }
                item["drawer_payload"] = build_drawer_payload(item)
                stocks.append(item)
        except Exception as e:
            print(f"Tinybird query failed for market ranking ({safe_tab}/{safe_market}): {e}")

    return {
        "stocks": stocks,
        "date": effective_date,
        "tab": safe_tab,
        "market": safe_market,
        "ranking_tabs": RANKING_TABS,
        "ranking_markets": RANKING_MARKETS,
    }


