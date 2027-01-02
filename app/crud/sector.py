from app.crud.market import format_market_cap
from app.crud.stock import compute_breakout_metrics, get_latest_rs_date
from tinybird.client import tinybird

SECTOR_MARKETS = [
    {"key": "ALL", "label": "전체"},
    {"key": "KOSPI", "label": "코스피"},
    {"key": "KOSDAQ", "label": "코스닥"},
]

_VALID_SECTOR_MARKETS = {m["key"] for m in SECTOR_MARKETS}


def normalize_sector_market(market_name: str | None) -> str:
    """시장 파라미터를 허용된 값(ALL/KOSPI/KOSDAQ)으로 정규화합니다."""
    if not market_name:
        return "ALL"
    upper = market_name.strip().upper()
    return upper if upper in _VALID_SECTOR_MARKETS else "ALL"


def parse_top_stocks(raw: str | None) -> list[dict]:
    """Tinybird 파이프의 '종목명|코드|등락률,...' 문자열을 리스트로 파싱합니다."""
    if not raw:
        return []
    result: list[dict] = []
    for token in str(raw).split(","):
        parts = token.strip().split("|")
        if len(parts) < 3:
            continue
        name, code, ratio_str = parts[0].strip(), parts[1].strip(), parts[2].strip()
        if not name or not code:
            continue
        try:
            ratio = float(ratio_str)
        except ValueError:
            ratio = 0.0
        result.append({"name": name, "code": code, "changes_ratio": round(ratio, 2)})
    return result


def get_sector_overview_data(
    date_str: str | None = None,
    market_name: str | None = None,
) -> dict:
    """기준일·시장별 WICS 10개 섹터 및 28개 산업군 집계 데이터를 조회하고 포맷팅합니다."""
    safe_market = normalize_sector_market(market_name)
    latest_date = get_latest_rs_date()
    target_date = date_str or latest_date

    industries: list[dict] = []
    sectors: list[dict] = []
    summary: dict = {}

    if target_date:
        try:
            res = tinybird.sector_overview.query(
                {"target_date": target_date, "market_name": safe_market}
            )
            rows = res.get("data", []) if res else []
        except Exception as e:
            print(f"Tinybird sector_overview query failed: {e}")
            rows = []

        sector_buckets: dict[str, dict] = {}
        for row in rows:
            stock_count = int(row.get("stock_count") or 0)
            total_marcap = int(row.get("total_marcap") or 0)
            total_amount = int(row.get("total_amount") or 0)
            weighted_ratio = round(float(row.get("weighted_changes_ratio") or 0.0), 2)
            avg_ratio = round(float(row.get("avg_changes_ratio") or 0.0), 2)
            avg_rs = round(float(row.get("avg_rs") or 0.0), 1)
            rs_80_plus = int(row.get("rs_80_plus_count") or 0)
            new_high_52w = int(row.get("new_high_52w_count") or 0)
            adv = int(row.get("advancing_count") or 0)
            unch = int(row.get("unchanged_count") or 0)
            dec = int(row.get("declining_count") or 0)

            adv_pct = round((adv / stock_count) * 100, 1) if stock_count > 0 else 0.0
            dec_pct = round((dec / stock_count) * 100, 1) if stock_count > 0 else 0.0

            item = {
                "sector_code": row.get("sector_code", ""),
                "sector_name": row.get("sector_name", ""),
                "industry_group_code": row.get("industry_group_code", ""),
                "industry_group_name": row.get("industry_group_name", ""),
                "stock_count": stock_count,
                "total_marcap": total_marcap,
                "marcap_formatted": format_market_cap(total_marcap),
                "total_amount": total_amount,
                "amount_formatted": format_market_cap(total_amount),
                "weighted_changes_ratio": weighted_ratio,
                "avg_changes_ratio": avg_ratio,
                "avg_rs": avg_rs,
                "rs_80_plus_count": rs_80_plus,
                "new_high_52w_count": new_high_52w,
                "advancing_count": adv,
                "unchanged_count": unch,
                "declining_count": dec,
                "advancing_pct": adv_pct,
                "declining_pct": dec_pct,
                "top_stocks": parse_top_stocks(row.get("top_stocks")),
            }
            industries.append(item)

            sc = item["sector_code"]
            if sc not in sector_buckets:
                sector_buckets[sc] = {
                    "sector_code": sc,
                    "sector_name": item["sector_name"],
                    "stock_count": 0,
                    "total_marcap": 0,
                    "total_amount": 0,
                    "_weighted_return_sum": 0.0,
                    "_rs_weighted_sum": 0.0,
                    "_rs_stock_count": 0,
                    "rs_80_plus_count": 0,
                    "new_high_52w_count": 0,
                    "advancing_count": 0,
                    "unchanged_count": 0,
                    "declining_count": 0,
                    "industries": [],
                }
            b = sector_buckets[sc]
            b["stock_count"] += stock_count
            b["total_marcap"] += total_marcap
            b["total_amount"] += total_amount
            b["_weighted_return_sum"] += total_marcap * weighted_ratio
            if avg_rs > 0 and stock_count > 0:
                b["_rs_weighted_sum"] += avg_rs * stock_count
                b["_rs_stock_count"] += stock_count
            b["rs_80_plus_count"] += rs_80_plus
            b["new_high_52w_count"] += new_high_52w
            b["advancing_count"] += adv
            b["unchanged_count"] += unch
            b["declining_count"] += dec
            b["industries"].append(item)

        for b in sector_buckets.values():
            tm = b["total_marcap"]
            sc_cnt = b["stock_count"]
            sectors.append(
                {
                    "sector_code": b["sector_code"],
                    "sector_name": b["sector_name"],
                    "stock_count": sc_cnt,
                    "total_marcap": tm,
                    "marcap_formatted": format_market_cap(tm),
                    "total_amount": b["total_amount"],
                    "amount_formatted": format_market_cap(b["total_amount"]),
                    "weighted_changes_ratio": round(b["_weighted_return_sum"] / tm, 2) if tm > 0 else 0.0,
                    "avg_rs": round(b["_rs_weighted_sum"] / b["_rs_stock_count"], 1) if b["_rs_stock_count"] > 0 else 0.0,
                    "rs_80_plus_count": b["rs_80_plus_count"],
                    "new_high_52w_count": b["new_high_52w_count"],
                    "advancing_count": b["advancing_count"],
                    "unchanged_count": b["unchanged_count"],
                    "declining_count": b["declining_count"],
                    "advancing_pct": round((b["advancing_count"] / sc_cnt) * 100, 1) if sc_cnt > 0 else 0.0,
                    "industries": sorted(b["industries"], key=lambda x: x["total_marcap"], reverse=True),
                }
            )
        sectors.sort(key=lambda x: x["total_marcap"], reverse=True)

        if industries:
            industries_by_rs = sorted(industries, key=lambda x: (x["avg_rs"], x["weighted_changes_ratio"]), reverse=True)
            industries_by_return = sorted(industries, key=lambda x: x["weighted_changes_ratio"], reverse=True)
            industries_by_amount = sorted(industries, key=lambda x: x["total_amount"], reverse=True)
            industries_by_highs = sorted(
                industries,
                key=lambda x: (x["new_high_52w_count"], x["rs_80_plus_count"], x["avg_rs"]),
                reverse=True,
            )
            summary = {
                "total_stocks": sum(i["stock_count"] for i in industries),
                "total_industries": len(industries),
                "total_sectors": len(sectors),
                "total_marcap_formatted": format_market_cap(sum(i["total_marcap"] for i in industries)),
                "total_amount_formatted": format_market_cap(sum(i["total_amount"] for i in industries)),
                "top_return_industry": industries_by_return[0],
                "top_rs_industry": industries_by_rs[0],
                "top_amount_industry": industries_by_amount[0],
                "top_highs_industry": industries_by_highs[0],
            }

    fallback_date: str | None = latest_date
    if not industries:
        from app.crud.date_state import resolve_missing_date_state

        _, resolved_fallback = resolve_missing_date_state(target_date)
        if resolved_fallback:
            fallback_date = resolved_fallback

    treemap_payload = {
        "date": target_date or "",
        "market": safe_market,
        "sectors": sectors,
        "industries": industries,
    }

    return {
        "date": target_date or "",
        "fallback_date": fallback_date or "",
        "market": safe_market,
        "industries": industries,
        "sectors": sectors,
        "summary": summary,
        "treemap_payload": treemap_payload,
        "has_data": bool(industries),
    }


def get_sector_stocks_data(
    date_str: str | None = None,
    industry_group_code: str | None = None,
    industry_code: str | None = None,
    sector_code: str | None = None,
    market_name: str | None = None,
    limit: int = 250,
) -> dict:
    """특정 WICS 산업군/업종/섹터의 소속 종목 리스트와 종목 트리맵 데이터를 반환합니다."""
    safe_market = normalize_sector_market(market_name)
    latest_date = get_latest_rs_date()
    target_date = date_str or latest_date
    clean_group = (industry_group_code or "").strip()
    clean_industry = (industry_code or "").strip()
    clean_sector = (sector_code or "").strip()

    stocks: list[dict] = []
    sector_name = ""
    industry_group_name = ""
    industry_name = ""

    if target_date and (clean_group or clean_industry or clean_sector):
        try:
            params: dict = {
                "target_date": target_date,
                "market_name": safe_market,
                "limit": limit,
            }
            if clean_industry:
                params["industry_code"] = clean_industry
            elif clean_group:
                params["industry_group_code"] = clean_group
            elif clean_sector:
                params["sector_code"] = clean_sector
            res = tinybird.sector_stocks.query(params)
            rows = res.get("data", []) if res else []
        except Exception as e:
            print(f"Tinybird sector_stocks query failed: {e}")
            rows = []

        for idx, row in enumerate(rows, start=1):
            if not sector_name:
                sector_name = row.get("sector_name", "")
            if not industry_group_name and (clean_group or clean_industry):
                industry_group_name = row.get("industry_group_name", "")
            if not industry_name and clean_industry:
                industry_name = row.get("industry_name", "")

            breakout = compute_breakout_metrics(
                close=row.get("close"),
                amount=row.get("amount"),
                prev_high_52w=row.get("prev_high_52w"),
                prev_high_all_time=row.get("prev_high_all_time"),
            )
            marcap = int(row.get("marcap") or 0)
            amount = int(row.get("amount") or 0)
            changes_ratio = round(float(row.get("changes_ratio") or 0.0), 2)
            rs_val = round(float(row.get("rs") or 0.0), 1)

            stocks.append(
                {
                    "rank": idx,
                    "name": row.get("name", ""),
                    "code": row.get("code", ""),
                    "market": row.get("market", ""),
                    "sector_code": row.get("sector_code", ""),
                    "sector_name": row.get("sector_name", ""),
                    "industry_group_code": row.get("industry_group_code", ""),
                    "industry_group_name": row.get("industry_group_name", ""),
                    "industry_code": row.get("industry_code", ""),
                    "industry_name": row.get("industry_name", ""),
                    "wgt": round(float(row.get("wgt") or 0.0), 2),
                    "close": breakout["close"],
                    "volume": int(row.get("volume") or 0),
                    "changes": int(row.get("changes") or 0),
                    "changes_ratio": changes_ratio,
                    "marcap": marcap,
                    "marcap_formatted": format_market_cap(marcap),
                    "amount": amount,
                    "amount_formatted": format_market_cap(amount),
                    "rs": rs_val,
                    "rs_1m": round(float(row.get("rs_1m") or 0.0), 1),
                    "rs_3m": round(float(row.get("rs_3m") or 0.0), 1),
                    "rs_6m": round(float(row.get("rs_6m") or 0.0), 1),
                    "rs_12m": round(float(row.get("rs_12m") or 0.0), 1),
                    "prev_high_52w": breakout["prev_high_52w"],
                    "prev_high_all_time": breakout["prev_high_all_time"],
                    "is_52w_high": breakout["is_52w_high"],
                    "is_all_time_high": breakout["is_all_time_high"],
                    "from_52w_high": breakout["pct_from_52w_high"],
                    "from_all_time_high": breakout["pct_from_all_time_high"],
                }
            )

    stock_treemap_items = [
        {
            "code": s["code"],
            "name": s["name"],
            "market": s["market"],
            "close": s["close"],
            "changes": s["changes"],
            "changes_ratio": s["changes_ratio"],
            "marcap": s["marcap"],
            "marcap_formatted": s["marcap_formatted"],
            "amount": s["amount"],
            "amount_formatted": s["amount_formatted"],
            "rs": s["rs"],
            "rs_1m": s["rs_1m"],
            "rs_3m": s["rs_3m"],
            "rs_6m": s["rs_6m"],
            "rs_12m": s["rs_12m"],
            "prev_high_52w": s["prev_high_52w"],
            "prev_high_all_time": s["prev_high_all_time"],
            "is_52w_high": s["is_52w_high"],
            "is_all_time_high": s["is_all_time_high"],
            "from_52w_high": s["from_52w_high"],
            "from_all_time_high": s["from_all_time_high"],
            "wgt": s["wgt"],
        }
        for s in stocks[:40]
    ]

    return {
        "date": target_date or "",
        "market": safe_market,
        "industry_group_code": clean_group or (stocks[0]["industry_group_code"] if stocks else ""),
        "industry_code": clean_industry,
        "sector_code": clean_sector or (stocks[0]["sector_code"] if stocks else ""),
        "sector_name": sector_name,
        "industry_group_name": industry_group_name,
        "industry_name": industry_name,
        "stocks": stocks,
        "stock_treemap_items": stock_treemap_items,
        "total_count": len(stocks),
    }
