from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

top_rs_stocks = define_endpoint(
    "top_rs_stocks",
    {
        "description": "Fetch top RS stocks for a given date and market.",
        "params": {
            "target_date": p.date().describe("The date to query RS scores for"),
            "market_name": p.string().optional("KOSPI").describe("Market to filter (e.g. KOSPI or KOSDAQ)"),
            "limit": p.int32().optional(5).describe("Number of stocks to return")
        },
        "nodes": [
            node(
                {
                    "name": "filtered_stocks",
                    "sql": """
                        SELECT
                            code,
                            name,
                            close,
                            changes_ratio,
                            marcap,
                            amount
                        FROM krx_daily_stocks
                        WHERE date = {{Date(target_date)}}
                          AND market LIKE concat('%', {{String(market_name, 'KOSPI')}}, '%')
                          AND marcap >= 200000000000
                          AND NOT match(name, '.*스팩.*')
                          AND NOT match(code, '.*[579KLMNO]$')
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
                    "name": "joined_and_filtered",
                    "sql": """
                        SELECT
                            s.name as name,
                            s.code as code,
                            s.close as close,
                            s.changes_ratio as changes_ratio,
                            s.marcap as marcap,
                            s.amount as amount,
                            i.rs as rs,
                            i.prev_high_52w as prev_high_52w,
                            i.prev_high_all_time as prev_high_all_time
                        FROM filtered_stocks s
                        ANY INNER JOIN filtered_adjusted i
                          ON s.code = i.code
                        ORDER BY
                            i.rs DESC,
                            i.rs_1m DESC,
                            i.rs_3m DESC,
                            i.rs_6m DESC,
                            i.rs_12m DESC
                        LIMIT {{Int32(limit, 5)}}
                    """,
                }
            ),
        ],
        "output": {
            "name": t.string(),
            "code": t.string(),
            "close": t.int32(),
            "changes_ratio": t.float32(),
            "marcap": t.int64(),
            "amount": t.int64(),
            "rs": t.float32(),
            "prev_high_52w": t.int32(),
            "prev_high_all_time": t.int32(),
        },
        "tokens": [{"token": app_token, "scope": "READ"}],
    },
)
