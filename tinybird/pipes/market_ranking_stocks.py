from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

market_ranking_stocks = define_endpoint(
    "market_ranking_stocks",
    {
        "description": "Fetch top-N market ranking stocks for a given date, metric, and market.",
        "params": {
            "target_date": p.date().describe("The trading date (YYYY-MM-DD) to query rankings for"),
            "metric": p.string().optional("rs").describe("Ranking metric: rs, amount, gainers, losers, volume, marcap"),
            "market_name": p.string().optional("ALL").describe("Market filter: ALL, KOSPI, or KOSDAQ"),
            "limit": p.int32().optional(50).describe("Number of stocks to return"),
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
                            close,
                            volume,
                            changes,
                            changes_ratio,
                            marcap,
                            amount
                        FROM krx_daily_stocks
                        WHERE date = {{Date(target_date)}}
                          AND NOT match(name, '.*스팩.*')
                          AND NOT match(code, '.*[579KLMNO]$')
                        {% if defined(market_name) and market_name != 'ALL' and market_name != '' %}
                          AND market LIKE concat('%', {{String(market_name)}}, '%')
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
                            rs,
                            rs_1m,
                            rs_3m,
                            rs_6m,
                            rs_12m,
                            prev_high_52w,
                            prev_high_all_time
                        FROM krx_daily_adjusted_stocks
                        WHERE date = {{Date(target_date)}}
                    """,
                }
            ),
            node(
                {
                    "name": "ranked_stocks",
                    "sql": """
                        SELECT
                            s.name AS name,
                            s.code AS code,
                            s.market AS market,
                            s.close AS close,
                            s.volume AS volume,
                            s.changes AS changes,
                            s.changes_ratio AS changes_ratio,
                            s.marcap AS marcap,
                            s.amount AS amount,
                            i.rs AS rs,
                            i.rs_1m AS rs_1m,
                            i.rs_3m AS rs_3m,
                            i.rs_6m AS rs_6m,
                            i.rs_12m AS rs_12m,
                            i.prev_high_52w AS prev_high_52w,
                            i.prev_high_all_time AS prev_high_all_time
                        FROM filtered_stocks s
                        ANY LEFT JOIN filtered_adjusted i
                          ON s.code = i.code
                        {% if metric == 'amount' %}
                        WHERE s.amount > 0
                        ORDER BY s.amount DESC, s.marcap DESC
                        {% elif metric == 'gainers' %}
                        WHERE s.volume > 0 AND s.changes_ratio > 0
                        ORDER BY s.changes_ratio DESC, s.amount DESC
                        {% elif metric == 'losers' %}
                        WHERE s.volume > 0 AND s.changes_ratio < 0
                        ORDER BY s.changes_ratio ASC, s.amount DESC
                        {% elif metric == 'volume' %}
                        WHERE s.volume > 0
                        ORDER BY s.volume DESC, s.amount DESC
                        {% elif metric == 'marcap' %}
                        WHERE s.marcap > 0
                        ORDER BY s.marcap DESC
                        {% else %}
                        WHERE i.rs > 0
                        ORDER BY
                            i.rs DESC,
                            i.rs_1m DESC,
                            i.rs_3m DESC,
                            i.rs_6m DESC,
                            i.rs_12m DESC,
                            s.marcap DESC
                        {% end %}
                        LIMIT {{Int32(limit, 50)}}
                    """,
                }
            ),
        ],
        "output": {
            "name": t.string(),
            "code": t.string(),
            "market": t.string(),
            "close": t.int32(),
            "volume": t.int64(),
            "changes": t.int32(),
            "changes_ratio": t.float32(),
            "marcap": t.int64(),
            "amount": t.int64(),
            "rs": t.float32(),
            "rs_1m": t.float32(),
            "rs_3m": t.float32(),
            "rs_6m": t.float32(),
            "rs_12m": t.float32(),
            "prev_high_52w": t.int32(),
            "prev_high_all_time": t.int32(),
        },
        "tokens": [{"token": app_token, "scope": "READ"}],
    },
)
