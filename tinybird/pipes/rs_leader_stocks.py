from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

rs_leader_stocks = define_endpoint(
    "rs_leader_stocks",
    {
        "description": "Fetch RS leader stocks (rs >= min_rs) for a given date, excluding SPACs, non-ordinary shares, and trading halts.",
        "params": {
            "target_date": p.date().describe("The trading date (YYYY-MM-DD) to query RS leaders for"),
            "min_rs": p.float32().optional(80.0).describe("Minimum RS score threshold (default 80.0)"),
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
                          AND rs >= {{Float32(min_rs, 80.0)}}
                    """,
                }
            ),
            node(
                {
                    "name": "joined_leaders",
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
                        ORDER BY
                            i.rs DESC,
                            i.rs_1m DESC,
                            i.rs_3m DESC,
                            i.rs_6m DESC,
                            i.rs_12m DESC,
                            s.marcap DESC
                        LIMIT 2000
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
