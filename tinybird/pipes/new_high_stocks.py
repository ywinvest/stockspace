from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

new_high_stocks = define_endpoint(
    "new_high_stocks",
    {
        "description": "Fetch 52-week new high and all-time high breakout stocks for a given trading date.",
        "params": {
            "target_date": p.date().describe("The trading date to query new-high breakouts for"),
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
                            changes,
                            changes_ratio,
                            marcap,
                            amount
                        FROM krx_daily_stocks
                        WHERE date = {{Date(target_date)}}
                          AND amount > 0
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
                          AND prev_high_52w > 0
                    """,
                }
            ),
            node(
                {
                    "name": "new_high_breakouts",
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
                            i.prev_high_52w AS prev_high_52w,
                            i.prev_high_all_time AS prev_high_all_time
                        FROM filtered_stocks s
                        ANY INNER JOIN filtered_adjusted i
                          ON s.code = i.code
                        WHERE s.close > i.prev_high_52w
                        ORDER BY
                            s.amount DESC,
                            i.rs DESC
                        LIMIT 5000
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
            "prev_high_52w": t.int32(),
            "prev_high_all_time": t.int32(),
        },
        "tokens": [{"token": app_token, "scope": "READ"}],
    },
)
