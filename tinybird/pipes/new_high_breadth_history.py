from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

new_high_breadth_history = define_endpoint(
    "new_high_breadth_history",
    {
        "description": "Fetch daily 52-week high and all-time high stock counts (overall and by KOSPI/KOSDAQ) over recent trading days.",
        "params": {
            "target_date": p.date().describe("The latest trading date to aggregate up to"),
            "days": p.int32().optional(20).describe("Number of recent trading days to return"),
        },
        "nodes": [
            node(
                {
                    "name": "daily_filtered_stocks",
                    "sql": """
                        SELECT
                            date,
                            code,
                            market,
                            close,
                            amount
                        FROM krx_daily_stocks
                        WHERE date <= {{Date(target_date)}}
                          AND date >= toDate({{Date(target_date)}}) - INTERVAL 60 DAY
                          AND amount > 0
                          AND NOT match(name, '.*스팩.*')
                          AND NOT match(code, '.*[579KLMNO]$')
                    """,
                }
            ),
            node(
                {
                    "name": "daily_filtered_adjusted",
                    "sql": """
                        SELECT
                            date,
                            code,
                            prev_high_52w,
                            prev_high_all_time
                        FROM krx_daily_adjusted_stocks
                        WHERE date <= {{Date(target_date)}}
                          AND date >= toDate({{Date(target_date)}}) - INTERVAL 60 DAY
                          AND prev_high_52w > 0
                    """,
                }
            ),
            node(
                {
                    "name": "daily_counts",
                    "sql": """
                        SELECT
                            s.date AS date,
                            countIf(i.prev_high_52w > 0 AND s.close > i.prev_high_52w) AS high_52w_count,
                            countIf(i.prev_high_all_time > 0 AND s.close > i.prev_high_all_time) AS ath_count,
                            countIf(i.prev_high_52w > 0 AND s.close > i.prev_high_52w AND s.market = 'KOSPI') AS kospi_52w_count,
                            countIf(i.prev_high_52w > 0 AND s.close > i.prev_high_52w AND s.market = 'KOSDAQ') AS kosdaq_52w_count,
                            countIf(i.prev_high_all_time > 0 AND s.close > i.prev_high_all_time AND s.market = 'KOSPI') AS kospi_ath_count,
                            countIf(i.prev_high_all_time > 0 AND s.close > i.prev_high_all_time AND s.market = 'KOSDAQ') AS kosdaq_ath_count
                        FROM daily_filtered_stocks s
                        INNER JOIN daily_filtered_adjusted i
                          ON s.date = i.date AND s.code = i.code
                        GROUP BY s.date
                        ORDER BY s.date DESC
                        LIMIT {{Int32(days, 20)}}
                    """,
                }
            ),
            node(
                {
                    "name": "ordered_history",
                    "sql": """
                        SELECT
                            date,
                            high_52w_count,
                            ath_count,
                            kospi_52w_count,
                            kosdaq_52w_count,
                            kospi_ath_count,
                            kosdaq_ath_count
                        FROM daily_counts
                        ORDER BY date ASC
                    """,
                }
            ),
        ],
        "output": {
            "date": t.date(),
            "high_52w_count": t.uint64(),
            "ath_count": t.uint64(),
            "kospi_52w_count": t.uint64(),
            "kosdaq_52w_count": t.uint64(),
            "kospi_ath_count": t.uint64(),
            "kosdaq_ath_count": t.uint64(),
        },
        "tokens": [{"token": app_token, "scope": "READ"}],
    },
)
