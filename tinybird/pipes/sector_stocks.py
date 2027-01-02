from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

sector_stocks = define_endpoint(
    "sector_stocks",
    {
        "description": "Fetch constituent stocks for a specific WICS industry group, industry, or sector on a given date.",
        "params": {
            "target_date": p.date().describe("The trading date (YYYY-MM-DD) to query stocks for"),
            "industry_group_code": p.string().optional("").describe("Optional WICS industry group code (e.g. G4530)"),
            "industry_code": p.string().optional("").describe("Optional WICS Level 3 industry code (e.g. 278)"),
            "sector_code": p.string().optional("").describe("Optional WICS sector code (e.g. G45)"),
            "market_name": p.string().optional("ALL").describe("Market filter: ALL, KOSPI, or KOSDAQ"),
            "limit": p.int32().optional(250).describe("Maximum number of stocks to return"),
        },
        "nodes": [
            node(
                {
                    "name": "filtered_sectors",
                    "sql": """
                        SELECT
                            code,
                            sector_code,
                            sector_name,
                            industry_group_code,
                            industry_group_name,
                            industry_code,
                            industry_name,
                            wgt
                        FROM krx_daily_stock_sectors
                        WHERE date = {{Date(target_date)}}
                          AND source = 'wics'
                        {% if defined(industry_code) and industry_code != '' %}
                          AND industry_code = {{String(industry_code)}}
                        {% elif defined(industry_group_code) and industry_group_code != '' %}
                          AND industry_group_code = {{String(industry_group_code)}}
                        {% elif defined(sector_code) and sector_code != '' %}
                          AND sector_code = {{String(sector_code)}}
                        {% end %}
                    """,
                }
            ),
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
                    "name": "constituent_stocks",
                    "sql": """
                        SELECT
                            s.name AS name,
                            s.code AS code,
                            s.market AS market,
                            sec.sector_code AS sector_code,
                            sec.sector_name AS sector_name,
                            sec.industry_group_code AS industry_group_code,
                            sec.industry_group_name AS industry_group_name,
                            sec.industry_code AS industry_code,
                            sec.industry_name AS industry_name,
                            sec.wgt AS wgt,
                            s.close AS close,
                            s.volume AS volume,
                            s.changes AS changes,
                            s.changes_ratio AS changes_ratio,
                            s.marcap AS marcap,
                            s.amount AS amount,
                            coalesce(a.rs, 0) AS rs,
                            coalesce(a.rs_1m, 0) AS rs_1m,
                            coalesce(a.rs_3m, 0) AS rs_3m,
                            coalesce(a.rs_6m, 0) AS rs_6m,
                            coalesce(a.rs_12m, 0) AS rs_12m,
                            coalesce(a.prev_high_52w, 0) AS prev_high_52w,
                            coalesce(a.prev_high_all_time, 0) AS prev_high_all_time
                        FROM filtered_sectors sec
                        INNER JOIN filtered_stocks s
                          ON sec.code = s.code
                        ANY LEFT JOIN filtered_adjusted a
                          ON s.code = a.code
                        ORDER BY s.marcap DESC, a.rs DESC
                        LIMIT {{Int32(limit, 250)}}
                    """,
                }
            ),
        ],
        "output": {
            "name": t.string(),
            "code": t.string(),
            "market": t.string(),
            "sector_code": t.string(),
            "sector_name": t.string(),
            "industry_group_code": t.string(),
            "industry_group_name": t.string(),
            "industry_code": t.string(),
            "industry_name": t.string(),
            "wgt": t.float32(),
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
