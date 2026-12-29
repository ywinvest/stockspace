from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

screen_stocks = define_endpoint(
    "screen_stocks",
    {
        "description": "Screen ordinary KRX stocks by trend-following criteria (RS, RS acceleration, MA trend, new highs, market cap, trading value, market, and search query).",
        "params": {
            "target_date": p.date().describe("The trading date (YYYY-MM-DD) to screen stocks for"),
            "search_query": p.string().optional("").describe("Optional search query matching stock name or code"),
            "market_name": p.string().optional("ALL").describe("Market filter: ALL, KOSPI, or KOSDAQ"),
            "min_rs": p.float32().optional(0.0).describe("Minimum RS score (0 = no filter)"),
            "rs_accel": p.uint8().optional(0).describe("1 to filter RS accelerating stocks (1M > 3M > 6M, 6M > 0)"),
            "ma_rising": p.string().optional("").describe("Rising MA filter by exact trading days: ma20/ma60 (5 trading days), ma120/ma240 (20 trading days)"),
            "ma_trend": p.string().optional("").describe("MA trend filter: stage2, aligned_20_60_120, above_ma20, above_ma60, above_ma240"),
            "new_high": p.string().optional("").describe("New high / 52w high proximity filter: 52w, ath, within_10, within_25"),
            "from_52w_low": p.string().optional("").describe("Distance above 52w low filter: above_30, above_50, above_100"),
            "vol_ratio": p.string().optional("").describe("Volume ratio vs 60-day average volume: surge_40 (1.4x+), surge_50 (1.5x+), surge_100 (2.0x+), dry_up (<=0.5x)"),
            "marcap_bucket": p.string().optional("").describe("Market cap bucket: over2000, over10000, under2000, 2000to10000"),
            "min_amount_eok": p.int64().optional(0).describe("Minimum trading value in 100M KRW (억)"),
            "limit": p.int32().optional(1000).describe("Maximum number of stocks to return"),
        },
        "nodes": [
            node(
                {
                    "name": "filtered_stocks",
                    "sql": """
                        SELECT
                            code,
                            name,
                            market,
                            high,
                            close,
                            changes,
                            changes_ratio,
                            marcap,
                            amount
                        FROM krx_daily_stocks
                        WHERE date = {{Date(target_date)}}
                          AND amount > 0
                          AND NOT match(name, '.*스팩.*')
                          AND NOT match(code, '.*[579KLMNO]$')
                        {% if defined(market_name) and market_name != 'ALL' and market_name != '' %}
                          AND market LIKE concat('%', {{String(market_name)}}, '%')
                        {% end %}
                        {% if defined(search_query) and search_query != '' %}
                          AND (
                              positionCaseInsensitiveUTF8(name, {{String(search_query)}}) > 0
                              OR positionCaseInsensitiveUTF8(code, {{String(search_query)}}) > 0
                          )
                        {% end %}
                        {% if marcap_bucket == 'over2000' %}
                          AND marcap >= 200000000000
                        {% elif marcap_bucket == 'over10000' %}
                          AND marcap >= 1000000000000
                        {% elif marcap_bucket == 'under2000' %}
                          AND marcap > 0 AND marcap < 200000000000
                        {% elif marcap_bucket == '2000to10000' %}
                          AND marcap >= 200000000000 AND marcap < 1000000000000
                        {% end %}
                        {% if defined(min_amount_eok) %}
                          AND amount >= {{Int64(min_amount_eok, 0)}} * 100000000
                        {% end %}
                    """,
                }
            ),
            node(
                {
                    "name": "filtered_adjusted",
                    "sql": """
                        SELECT
                            code,
                            low AS adj_low,
                            close AS adj_close,
                            volume AS adj_volume,
                            rs,
                            rs_1m,
                            rs_3m,
                            rs_6m,
                            rs_12m,
                            ma20,
                            ma60,
                            ma120,
                            ma240,
                            prev_high_52w,
                            prev_high_all_time,
                            prev_low_52w,
                            prev_low_all_time,
                            volume_ma20,
                            volume_ma60
                        FROM krx_daily_adjusted_stocks
                        WHERE date = {{Date(target_date)}}
                    """,
                }
            ),
            node(
                {
                    "name": "prev_ma_5d",
                    "sql": """
                        SELECT
                            code,
                            ma20 AS prev_ma20,
                            ma60 AS prev_ma60
                        FROM krx_daily_adjusted_stocks
                        WHERE date = (
                            SELECT date
                            FROM krx_daily_adjusted_stocks
                            WHERE date < toDate({{Date(target_date)}})
                              AND date >= toDate({{Date(target_date)}}) - INTERVAL 21 DAY
                            GROUP BY date
                            ORDER BY date DESC
                            LIMIT 1 OFFSET 4
                        )
                    """,
                }
            ),
            node(
                {
                    "name": "prev_ma_20d",
                    "sql": """
                        SELECT
                            code,
                            ma120 AS prev_ma120,
                            ma240 AS prev_ma240
                        FROM krx_daily_adjusted_stocks
                        WHERE date = (
                            SELECT date
                            FROM krx_daily_adjusted_stocks
                            WHERE date < toDate({{Date(target_date)}})
                              AND date >= toDate({{Date(target_date)}}) - INTERVAL 60 DAY
                            GROUP BY date
                            ORDER BY date DESC
                            LIMIT 1 OFFSET 19
                        )
                    """,
                }
            ),
            node(
                {
                    "name": "screened",
                    "sql": """
                        SELECT
                            s.name AS name,
                            s.code AS code,
                            s.market AS market,
                            s.close AS close,
                            s.changes AS changes,
                            s.changes_ratio AS changes_ratio,
                            s.marcap AS marcap,
                            s.amount AS amount,
                            i.rs AS rs,
                            i.rs_1m AS rs_1m,
                            i.rs_3m AS rs_3m,
                            i.rs_6m AS rs_6m,
                            i.rs_12m AS rs_12m,
                            i.ma20 AS ma20,
                            i.ma60 AS ma60,
                            i.ma120 AS ma120,
                            i.ma240 AS ma240,
                            i.prev_high_52w AS prev_high_52w,
                            i.prev_high_all_time AS prev_high_all_time,
                            i.prev_low_52w AS prev_low_52w,
                            i.prev_low_all_time AS prev_low_all_time,
                            i.volume_ma20 AS volume_ma20,
                            i.volume_ma60 AS volume_ma60
                        FROM filtered_stocks s
                        ANY LEFT JOIN filtered_adjusted i
                          ON s.code = i.code
                        {% if ma_rising == 'ma20' or ma_rising == 'ma60' %}
                        ANY LEFT JOIN prev_ma_5d p5
                          ON s.code = p5.code
                        {% elif ma_rising == 'ma120' or ma_rising == 'ma240' %}
                        ANY LEFT JOIN prev_ma_20d p20
                          ON s.code = p20.code
                        {% end %}
                        WHERE 1 = 1
                        {% if defined(min_rs) %}
                          AND i.rs >= {{Float32(min_rs, 0.0)}}
                        {% end %}
                        {% if defined(rs_accel) %}
                          AND ({{UInt8(rs_accel, 0)}} = 0 OR (i.rs_6m > 0 AND i.rs_1m > i.rs_3m AND i.rs_3m > i.rs_6m))
                        {% end %}
                        {% if ma_rising == 'ma20' %}
                          AND i.ma20 > 0 AND p5.prev_ma20 > 0 AND i.ma20 > p5.prev_ma20
                        {% elif ma_rising == 'ma60' %}
                          AND i.ma60 > 0 AND p5.prev_ma60 > 0 AND i.ma60 > p5.prev_ma60
                        {% elif ma_rising == 'ma120' %}
                          AND i.ma120 > 0 AND p20.prev_ma120 > 0 AND i.ma120 > p20.prev_ma120
                        {% elif ma_rising == 'ma240' %}
                          AND i.ma240 > 0 AND p20.prev_ma240 > 0 AND i.ma240 > p20.prev_ma240
                        {% end %}
                        {% if ma_trend == 'stage2' %}
                          AND i.ma240 > 0 AND s.close > i.ma60 AND i.ma60 > i.ma120 AND i.ma120 > i.ma240
                        {% elif ma_trend == 'aligned_20_60_120' %}
                          AND i.ma120 > 0 AND s.close > i.ma20 AND i.ma20 > i.ma60 AND i.ma60 > i.ma120
                        {% elif ma_trend == 'above_ma20' %}
                          AND i.ma20 > 0 AND s.close > i.ma20
                        {% elif ma_trend == 'above_ma60' %}
                          AND i.ma60 > 0 AND s.close > i.ma60
                        {% elif ma_trend == 'above_ma240' %}
                          AND i.ma240 > 0 AND s.close > i.ma240
                        {% end %}
                        {% if new_high == '52w' %}
                          AND ((i.prev_high_52w > 0 AND s.close > i.prev_high_52w) OR (i.prev_high_all_time > 0 AND s.close > i.prev_high_all_time))
                        {% elif new_high == 'ath' %}
                          AND (i.prev_high_all_time > 0 AND s.close > i.prev_high_all_time)
                        {% elif new_high == 'within_10' %}
                          AND (i.prev_high_52w > 0 AND s.close >= greatest(i.prev_high_52w, s.high) * 0.90)
                        {% elif new_high == 'within_25' %}
                          AND (i.prev_high_52w > 0 AND s.close >= greatest(i.prev_high_52w, s.high) * 0.75)
                        {% end %}
                        {% if from_52w_low == 'above_30' %}
                          AND (i.prev_low_52w > 0 AND i.adj_close >= least(i.prev_low_52w, if(i.adj_low > 0, i.adj_low, i.prev_low_52w)) * 1.30)
                        {% elif from_52w_low == 'above_50' %}
                          AND (i.prev_low_52w > 0 AND i.adj_close >= least(i.prev_low_52w, if(i.adj_low > 0, i.adj_low, i.prev_low_52w)) * 1.50)
                        {% elif from_52w_low == 'above_100' %}
                          AND (i.prev_low_52w > 0 AND i.adj_close >= least(i.prev_low_52w, if(i.adj_low > 0, i.adj_low, i.prev_low_52w)) * 2.00)
                        {% end %}
                        {% if vol_ratio == 'surge_40' %}
                          AND (i.volume_ma60 > 0 AND i.adj_volume >= i.volume_ma60 * 1.4)
                        {% elif vol_ratio == 'surge_50' %}
                          AND (i.volume_ma60 > 0 AND i.adj_volume >= i.volume_ma60 * 1.5)
                        {% elif vol_ratio == 'surge_100' %}
                          AND (i.volume_ma60 > 0 AND i.adj_volume >= i.volume_ma60 * 2.0)
                        {% elif vol_ratio == 'dry_up' %}
                          AND (i.volume_ma60 > 0 AND i.adj_volume > 0 AND i.adj_volume <= i.volume_ma60 * 0.5)
                        {% end %}
                        ORDER BY
                            i.rs DESC,
                            i.rs_1m DESC,
                            i.rs_3m DESC,
                            i.rs_6m DESC,
                            i.rs_12m DESC,
                            s.marcap DESC
                        LIMIT {{Int32(limit, 1000)}}
                    """,
                }
            ),
        ],
        "output": {
            "name": t.string(),
            "code": t.string(),
            "market": t.string(),
            "close": t.int32(),
            "changes": t.int32(),
            "changes_ratio": t.float32(),
            "marcap": t.int64(),
            "amount": t.int64(),
            "rs": t.float32(),
            "rs_1m": t.float32(),
            "rs_3m": t.float32(),
            "rs_6m": t.float32(),
            "rs_12m": t.float32(),
            "ma20": t.float32(),
            "ma60": t.float32(),
            "ma120": t.float32(),
            "ma240": t.float32(),
            "prev_high_52w": t.int32(),
            "prev_high_all_time": t.int32(),
            "prev_low_52w": t.int32(),
            "prev_low_all_time": t.int32(),
            "volume_ma20": t.int64(),
            "volume_ma60": t.int64(),
        },
        "tokens": [{"token": app_token, "scope": "READ"}],
    },
)
