from typing import Any

from app.crud.market import format_market_cap
from app.crud.stock import build_drawer_payload, compute_breakout_metrics, get_latest_rs_date
from tinybird.client import tinybird

SCREENER_PRESETS: list[dict[str, Any]] = [
    {
        "key": "minervini",
        "label": "미너비니 트렌드",
        "desc": "RS 80+ · 장기정배열(60>120>240) · 240일선 상승(20거래일) · 52주고점 -25% 이내 · 52주저점 +30% 이상",
        "filters": {
            "min_rs": "80",
            "ma_trend": "stage2",
            "ma_rising": "ma240",
            "new_high": "within_25",
            "from_52w_low": "above_30",
        },
        "help": {
            "badge": "공식 8대 기준",
            "summary": "마크 미너비니(Mark Minervini)의 2단계(Stage 2) 상승 추세 선별 공식인 Trend Template을 국내 시장에 맞춰 구현한 전략입니다.",
            "official_rules": [
                "현재가 > 150일선 및 200일선",
                "150일선 > 200일선",
                "200일 이동평균선이 최소 1개월 이상 상승 추세 (선호 4~5개월)",
                "50일선 > 150일선 및 200일선",
                "현재가 > 50일선",
                "현재가가 52주 저점 대비 +30% 이상 (2017년 저서는 +25%)",
                "현재가가 52주 고점 대비 -25% 이내",
                "RS 70 이상 (저자 선호 80~90+)",
            ],
            "rules": [
                "국내 이평선 매핑: 현재가 > 60일선 > 120일선 > 240일선",
                "240일선 상승 (정확히 20거래일 전 대비)",
                "52주 저점 대비 +30% 이상 · 52주 고점 대비 -25% 이내",
                "상대강도(RS) 80 이상 (시장 상위 20% 주도주)",
            ],
            "note": "미국 원서의 50·150·200일선은 국내 KRX 표준 이평선 체계(60·120·240일선)로 매핑했습니다.",
            "sources": [
                {
                    "label": "참고 도서: Mark Minervini, 《Trade Like a Stock Market Wizard》 (2013, Ch. 5) · 《Think & Trade Like a Champion》 (2017)",
                    "url": "",
                },
                {
                    "label": "참고 가이드: Deepvue — Mark Minervini Trend Template 8대 기준 해설",
                    "url": "https://deepvue.com/screener/minervini-trend-template/",
                },
            ],
        },
    },
    {
        "key": "oneil",
        "label": "오닐 주도주 돌파",
        "desc": "RS 80+ · 52주 신고가 · 거래량 1.5배+ · 100억+",
        "filters": {
            "min_rs": "80",
            "new_high": "52w",
            "vol_ratio": "surge_50",
            "min_amount": "100",
        },
        "help": {
            "badge": "CAN SLIM 돌파",
            "summary": "윌리엄 오닐(William J. O'Neil)의 CAN SLIM 투자법 중 신고가(N)·주도주(L)·수급(S) 가격 돌파 원칙을 국내 시장에 맞춰 적용한 전략입니다.",
            "official_rules": [
                "N (New Highs): 베이스 돌파와 함께 52주 신고가 경신",
                "L (Leader): 시장 상위 주도주 (RS 80+ 선호)",
                "S (Supply & Demand): 돌파 당일 거래량이 50일 평균 대비 +40~50% 이상 급증",
            ],
            "rules": [
                "종가 기준 52주 신고가 돌파 (당일 종가 > 직전 52주 최고가)",
                "상대강도(RS) 80 이상",
                "당일 거래량 ≥ 60일 평균 거래량 1.5배 (+50% 이상 급증)",
                "일 거래대금 100억 원 이상 (유동성·기관 수급 필터)",
            ],
            "note": "미국 원서의 50일 평균 거래량은 국내 KRX 표준 거래량 이평선 체계(60일 평균 거래량)로 매핑했습니다.",
            "sources": [
                {
                    "label": "참고 도서: William J. O'Neil, 《How to Make Money in Stocks》 (4th Ed., McGraw-Hill)",
                    "url": "",
                },
                {
                    "label": "참고 가이드: Wikipedia — CAN SLIM 7대 기준 해설",
                    "url": "https://en.wikipedia.org/wiki/CAN_SLIM",
                },
            ],
        },
    },
    {
        "key": "rs_accel",
        "label": "RS 모멘텀 가속",
        "desc": "RS 80+ · 1M>3M>6M · 20MA 위",
        "filters": {"min_rs": "80", "rs_accel": "1", "ma_trend": "above_ma20"},
        "help": {
            "badge": "모멘텀 가속",
            "summary": "단기 상대강도가 중기·장기 상대강도를 순차적으로 상회(1M > 3M > 6M)하며 20일선 위에서 탄력이 붙는 종목을 선별하는 추세추종 실전 모멘텀 전략입니다.",
            "rules": [
                "상대강도(RS) 80 이상",
                "RS 가속: 1개월 RS > 3개월 RS > 6개월 RS (6개월 RS > 0)",
                "현재가 > 20일 이동평균선 (단기 상승 추세 유지)",
            ],
            "note": "특정 저서의 단일 공식이 아닌, 윌리엄 오닐의 상대강도(RS) 개념과 단기 모멘텀 가속 원리를 결합한 플랫폼 큐레이션 전략입니다.",
            "sources": [
                {
                    "label": "참고 도서: William J. O'Neil, 《How to Make Money in Stocks》 (L: Leader / Relative Price Strength)",
                    "url": "",
                },
                {
                    "label": "참고 가이드: Wikipedia — CAN SLIM (Leader & Relative Price Strength)",
                    "url": "https://en.wikipedia.org/wiki/CAN_SLIM",
                },
            ],
        },
    },
    {
        "key": "large_leader",
        "label": "대형 주도주",
        "desc": "시총 1조+ · RS 80+ · 60MA 위",
        "filters": {"marcap": "over10000", "min_rs": "80", "ma_trend": "above_ma60"},
        "help": {
            "badge": "기관 · 대형주",
            "summary": "시가총액 1조 원 이상의 대형주 중 시장 대비 상대강도가 최상위권(RS 80+)이면서 중기 수급선(60일선) 위에서 안정적으로 상승하는 기관 선호 주도주를 선별합니다.",
            "rules": [
                "시가총액 1조 원 이상 (대형주 유니버스)",
                "상대강도(RS) 80 이상",
                "현재가 > 60일 이동평균선 (중기 수급선 지지)",
            ],
            "note": "오닐의 'I(Institutional Sponsorship: 기관 수급)'와 추세추종 리스크 관리 관점을 국내 대형주 시장에 맞춰 구성한 플랫폼 큐레이션 전략입니다.",
            "sources": [
                {
                    "label": "참고 도서: William J. O'Neil, 《How to Make Money in Stocks》 (I: Institutional Sponsorship)",
                    "url": "",
                },
                {
                    "label": "참고 가이드: Wikipedia — CAN SLIM (Institutional Sponsorship)",
                    "url": "https://en.wikipedia.org/wiki/CAN_SLIM",
                },
            ],
        },
    },
]
PRESET_MAP: dict[str, dict[str, Any]] = {p["key"]: p for p in SCREENER_PRESETS}

SCREENER_MARKETS: list[dict[str, str]] = [
    {"key": "ALL", "label": "전체"},
    {"key": "KOSPI", "label": "코스피"},
    {"key": "KOSDAQ", "label": "코스닥"},
]

RS_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "RS 전체"},
    {"value": "70", "label": "RS 70+"},
    {"value": "80", "label": "RS 80+"},
    {"value": "90", "label": "RS 90+"},
]

MA_TREND_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "이평선 전체"},
    {"value": "stage2", "label": "장기정배열 (60>120>240)"},
    {"value": "aligned_20_60_120", "label": "정배열 (20>60>120)"},
    {"value": "above_ma20", "label": "20일선 위"},
    {"value": "above_ma60", "label": "60일선 위"},
    {"value": "above_ma240", "label": "240일선 위"},
]

MA_RISING_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "이평선 상승 전체"},
    {"value": "ma20", "label": "20일선 상승 (5거래일)"},
    {"value": "ma60", "label": "60일선 상승 (5거래일)"},
    {"value": "ma120", "label": "120일선 상승 (20거래일)"},
    {"value": "ma240", "label": "240일선 상승 (20거래일)"},
]

NEW_HIGH_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "신고가 전체"},
    {"value": "52w", "label": "52주 신고가"},
    {"value": "ath", "label": "역사적 신고가"},
    {"value": "within_10", "label": "52주 고점 -10% 이내"},
    {"value": "within_25", "label": "52주 고점 -25% 이내"},
]

FROM_52W_LOW_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "52주 저점 전체"},
    {"value": "above_30", "label": "52주 저점 +30% 이상"},
    {"value": "above_50", "label": "52주 저점 +50% 이상"},
    {"value": "above_100", "label": "52주 저점 +100% 이상"},
]

VOL_RATIO_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "거래량 전체"},
    {"value": "surge_40", "label": "60일 평균 1.4배+"},
    {"value": "surge_50", "label": "60일 평균 1.5배+"},
    {"value": "surge_100", "label": "60일 평균 2배+"},
    {"value": "dry_up", "label": "거래량 건조 (0.5배↓)"},
]

MARCAP_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "시가총액 전체"},
    {"value": "over2000", "label": "2천억 이상"},
    {"value": "over10000", "label": "1조 이상"},
    {"value": "2000to10000", "label": "2천억 ~ 1조"},
    {"value": "under2000", "label": "2천억 미만"},
]

AMOUNT_OPTIONS: list[dict[str, str]] = [
    {"value": "", "label": "거래대금 전체"},
    {"value": "50", "label": "50억 이상"},
    {"value": "100", "label": "100억 이상"},
    {"value": "500", "label": "500억 이상"},
]

VALID_MARKETS = {m["key"] for m in SCREENER_MARKETS}
VALID_MIN_RS = {o["value"] for o in RS_OPTIONS}
VALID_MA_TRENDS = {o["value"] for o in MA_TREND_OPTIONS}
VALID_MA_RISINGS = {o["value"] for o in MA_RISING_OPTIONS}
VALID_NEW_HIGHS = {o["value"] for o in NEW_HIGH_OPTIONS}
VALID_FROM_52W_LOWS = {o["value"] for o in FROM_52W_LOW_OPTIONS}
VALID_VOL_RATIOS = {o["value"] for o in VOL_RATIO_OPTIONS}
VALID_MARCAPS = {o["value"] for o in MARCAP_OPTIONS}
VALID_AMOUNTS = {o["value"] for o in AMOUNT_OPTIONS}


def normalize_screener_params(
    q: str | None = None,
    market: str | None = None,
    min_rs: str | None = None,
    rs_accel: str | None = None,
    ma_trend: str | None = None,
    ma_rising: str | None = None,
    new_high: str | None = None,
    from_52w_low: str | None = None,
    vol_ratio: str | None = None,
    marcap: str | None = None,
    min_amount: str | None = None,
    preset: str | None = None,
) -> dict[str, str]:
    """스크리너 쿼리 파라미터를 화이트리스트 기준으로 정규화합니다."""
    preset_key = (preset or "").strip().lower()
    if preset_key not in PRESET_MAP:
        preset_key = ""

    preset_filters = PRESET_MAP[preset_key]["filters"] if preset_key else {}

    has_any_explicit_filter = any(
        val is not None
        for val in (q, min_rs, rs_accel, ma_trend, ma_rising, new_high, from_52w_low, vol_ratio, marcap, min_amount)
    )

    if preset_key and not has_any_explicit_filter:
        raw_marcap = preset_filters.get("marcap", "")
        raw_min_rs = preset_filters.get("min_rs", "")
        raw_rs_accel = preset_filters.get("rs_accel", "")
        raw_ma_trend = preset_filters.get("ma_trend", "")
        raw_ma_rising = preset_filters.get("ma_rising", "")
        raw_new_high = preset_filters.get("new_high", "")
        raw_from_52w_low = preset_filters.get("from_52w_low", "")
        raw_vol_ratio = preset_filters.get("vol_ratio", "")
        raw_min_amount = preset_filters.get("min_amount", "")
    else:
        raw_marcap = "over2000" if (marcap is None and not has_any_explicit_filter) else (marcap or "")
        raw_min_rs = min_rs or ""
        raw_rs_accel = rs_accel or ""
        raw_ma_trend = ma_trend or ""
        raw_ma_rising = ma_rising or ""
        raw_new_high = new_high or ""
        raw_from_52w_low = from_52w_low or ""
        raw_vol_ratio = vol_ratio or ""
        raw_min_amount = min_amount or ""

    norm_market = (market or "ALL").strip().upper()
    if norm_market not in VALID_MARKETS:
        norm_market = "ALL"

    norm_min_rs = raw_min_rs.strip()
    if norm_min_rs not in VALID_MIN_RS:
        norm_min_rs = ""

    norm_rs_accel = "1" if raw_rs_accel.strip().lower() in ("1", "true", "on") else ""

    norm_ma_trend = raw_ma_trend.strip().lower()
    if norm_ma_trend not in VALID_MA_TRENDS:
        norm_ma_trend = ""

    norm_ma_rising = raw_ma_rising.strip().lower()
    if norm_ma_rising not in VALID_MA_RISINGS:
        norm_ma_rising = ""

    norm_new_high = raw_new_high.strip().lower()
    if norm_new_high not in VALID_NEW_HIGHS:
        norm_new_high = ""

    norm_from_52w_low = raw_from_52w_low.strip().lower()
    if norm_from_52w_low not in VALID_FROM_52W_LOWS:
        norm_from_52w_low = ""

    norm_vol_ratio = raw_vol_ratio.strip().lower()
    if norm_vol_ratio not in VALID_VOL_RATIOS:
        norm_vol_ratio = ""

    norm_marcap = raw_marcap.strip()
    if norm_marcap not in VALID_MARCAPS:
        norm_marcap = ""

    norm_min_amount = raw_min_amount.strip()
    if norm_min_amount not in VALID_AMOUNTS:
        norm_min_amount = ""

    norm_q = (q or "").strip()[:40]

    return {
        "q": norm_q,
        "market": norm_market,
        "min_rs": norm_min_rs,
        "rs_accel": norm_rs_accel,
        "ma_trend": norm_ma_trend,
        "ma_rising": norm_ma_rising,
        "new_high": norm_new_high,
        "from_52w_low": norm_from_52w_low,
        "vol_ratio": norm_vol_ratio,
        "marcap": norm_marcap,
        "min_amount": norm_min_amount,
        "preset": preset_key,
    }


_CHOSUNG_LIST: tuple[str, ...] = (
    "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ",
    "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ",
)
_CHOSUNG_SET: frozenset[str] = frozenset(_CHOSUNG_LIST)


def _has_chosung_jamo(text: str) -> bool:
    """검색어에 한글 초성 자모(ㄱ~ㅎ)가 포함되어 있는지 확인합니다."""
    return any(ch in _CHOSUNG_SET for ch in text)


def _char_to_chosung(ch: str) -> str:
    """한글 완성형 음절을 초성 자모로 변환하고, 그 외 문자는 소문자로 반환합니다."""
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        return _CHOSUNG_LIST[(code - 0xAC00) // 588]
    return ch.lower()


def matches_stock_query(name: str, code: str, query: str) -> bool:
    """종목명·코드에 대해 일반 부분 일치, 순수 초성(ㅅㅅㅈㅈ), 혼합(삼성ㅈㅈ, SKㅎㅇ) 검색을 수행합니다."""
    q = query.strip().lower()
    if not q:
        return True

    name_lower = name.lower()
    code_lower = code.lower()
    if q in name_lower or q in code_lower:
        return True

    if not _has_chosung_jamo(q):
        return False

    q_len = len(q)
    n_len = len(name_lower)
    if q_len > n_len:
        return False

    for start in range(n_len - q_len + 1):
        matched = True
        for offset in range(q_len):
            q_ch = q[offset]
            t_ch = name_lower[start + offset]
            if q_ch in _CHOSUNG_SET:
                if _char_to_chosung(t_ch) != q_ch:
                    matched = False
                    break
            elif t_ch != q_ch:
                matched = False
                break
        if matched:
            return True
    return False


def get_screener_data(
    date_str: str | None = None,
    filters: dict[str, str] | None = None,
    limit: int = 3000,
) -> dict[str, Any]:
    """Tinybird screen_stocks 파이프를 호출해 스크리너 결과 종목 목록과 시장별 카운트를 반환합니다."""
    norm = filters or normalize_screener_params()
    effective_date = date_str or get_latest_rs_date()

    use_chosung_filter = bool(norm["q"] and _has_chosung_jamo(norm["q"]))

    market_counts: dict[str, int] = {"ALL": 0, "KOSPI": 0, "KOSDAQ": 0}
    stocks: list[dict[str, Any]] = []
    if effective_date:
        query_params: dict[str, Any] = {
            "target_date": effective_date,
            "market_name": "ALL",
            "limit": limit,
        }
        if norm["q"] and not use_chosung_filter:
            query_params["search_query"] = norm["q"]
        if norm["min_rs"]:
            query_params["min_rs"] = float(norm["min_rs"])
        if norm["rs_accel"] == "1":
            query_params["rs_accel"] = 1
        if norm["ma_trend"]:
            query_params["ma_trend"] = norm["ma_trend"]
        if norm["ma_rising"]:
            query_params["ma_rising"] = norm["ma_rising"]
        if norm["new_high"]:
            query_params["new_high"] = norm["new_high"]
        if norm["from_52w_low"]:
            query_params["from_52w_low"] = norm["from_52w_low"]
        if norm["vol_ratio"]:
            query_params["vol_ratio"] = norm["vol_ratio"]
        if norm["marcap"]:
            query_params["marcap_bucket"] = norm["marcap"]
        if norm["min_amount"]:
            query_params["min_amount_eok"] = int(norm["min_amount"])

        try:
            res = tinybird.screen_stocks.query(query_params)
            rank_counter = 0
            for row in res.get("data", []):
                row_name = str(row.get("name") or "")
                row_code = str(row.get("code") or "")
                if use_chosung_filter and not matches_stock_query(row_name, row_code, norm["q"]):
                    continue

                raw_market = str(row.get("market") or "")
                display_market = "KOSPI" if "KOSPI" in raw_market else "KOSDAQ"

                market_counts["ALL"] += 1
                market_counts[display_market] += 1

                if norm["market"] != "ALL" and display_market != norm["market"]:
                    continue

                rank_counter += 1
                breakout = compute_breakout_metrics(
                    close=row.get("close"),
                    amount=row.get("amount"),
                    prev_high_52w=row.get("prev_high_52w"),
                    prev_high_all_time=row.get("prev_high_all_time"),
                )
                marcap_val = int(row.get("marcap") or 0)
                amount_val = breakout["amount"]
                close_val = breakout["close"]

                rs = float(row.get("rs") or 0.0)
                rs_1m = float(row.get("rs_1m") or 0.0)
                rs_3m = float(row.get("rs_3m") or 0.0)
                rs_6m = float(row.get("rs_6m") or 0.0)
                rs_12m = float(row.get("rs_12m") or 0.0)

                ma60 = float(row.get("ma60") or 0.0)
                ma120 = float(row.get("ma120") or 0.0)
                ma240 = float(row.get("ma240") or 0.0)

                is_rs_accelerating = bool(
                    rs >= 80.0 and rs_6m > 0 and rs_1m > rs_3m and rs_3m > rs_6m
                )
                is_stage2 = bool(
                    ma240 > 0 and close_val > ma60 and ma60 > ma120 and ma120 > ma240
                )

                item: dict[str, Any] = {
                    "rank": rank_counter,
                    "date": effective_date,
                    "name": row.get("name") or "",
                    "code": row.get("code") or "",
                    "market": display_market,
                    "close": close_val,
                    "changes": int(row.get("changes") or 0),
                    "changes_ratio": float(row.get("changes_ratio") or 0.0),
                    "marcap": marcap_val,
                    "amount": amount_val,
                    "marcap_formatted": format_market_cap(marcap_val) if marcap_val > 0 else "-",
                    "amount_formatted": format_market_cap(amount_val) if amount_val > 0 else "-",
                    "rs": rs,
                    "rs_1m": rs_1m,
                    "rs_3m": rs_3m,
                    "rs_6m": rs_6m,
                    "rs_12m": rs_12m,
                    "is_rs_accelerating": is_rs_accelerating,
                    "is_stage2": is_stage2,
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
            print(f"Tinybird query failed for screen_stocks: {e}")

    is_no_data_date = False
    fallback_date: str | None = None
    if not stocks and market_counts["ALL"] == 0:
        from app.crud.date_state import resolve_missing_date_state

        is_no_data_date, fallback_date = resolve_missing_date_state(effective_date)

    return {
        "stocks": stocks,
        "total_count": len(stocks),
        "market_counts": market_counts,
        "date": effective_date or "",
        "filters": norm,
        "is_no_data_date": is_no_data_date,
        "fallback_date": fallback_date,
    }
