from tinybird_sdk import define_endpoint, node, p, t
from tinybird.tokens import app_token

sector_overview = define_endpoint(
    "sector_overview",
    {
        "description": "Aggregate WICS 3-level metrics (sector, industry_group, industry) for a given date and market.",
        "params": {
            "target_date": p.date().describe("The trading date (YYYY-MM-DD) to query sector overview for"),
            "market_name": p.string().optional("ALL").describe("Market filter: ALL, KOSPI, or KOSDAQ"),
        },
        "nodes": [
            node(
                {
                    "name": "base_sectors",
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
                    """,
                }
            ),
            node(
                {
                    "name": "base_stocks",
                    "sql": """
                        SELECT
                            code,
                            name,
                            market,
                            close,
                            changes_ratio,
                            marcap,
                            amount,
                            toUInt8(
                                NOT match(name, '.*스팩.*')
                                AND NOT match(code, '.*[579KLMNO]$')
                                AND market != 'KONEX'
                            ) AS is_common
                        FROM krx_daily_stocks
                        WHERE date = {{Date(target_date)}}
                        {% if defined(market_name) and market_name != 'ALL' and market_name != '' %}
                          AND market LIKE concat('%', {{String(market_name)}}, '%')
                        {% end %}
                    """,
                }
            ),
            node(
                {
                    "name": "base_adjusted",
                    "sql": """
                        SELECT
                            code,
                            rs,
                            prev_high_52w
                        FROM krx_daily_adjusted_stocks
                        WHERE date = {{Date(target_date)}}
                    """,
                }
            ),
            node(
                {
                    "name": "joined_sector_stocks",
                    "sql": """
                        SELECT
                            sec.sector_code AS sector_code,
                            sec.sector_name AS sector_name,
                            sec.industry_group_code AS industry_group_code,
                            sec.industry_group_name AS industry_group_name,
                            if(sec.industry_code != '', sec.industry_code, sec.industry_group_code) AS industry_code,
                            if(sec.industry_name != '', sec.industry_name, sec.industry_group_name) AS industry_name,
                            s.code AS code,
                            s.name AS name,
                            s.close AS close,
                            s.changes_ratio AS changes_ratio,
                            s.marcap AS marcap,
                            s.amount AS amount,
                            s.is_common AS is_common,
                            coalesce(a.rs, 0) AS rs,
                            coalesce(a.prev_high_52w, 0) AS prev_high_52w
                        FROM base_sectors sec
                        INNER JOIN base_stocks s
                          ON sec.code = s.code
                        ANY LEFT JOIN base_adjusted a
                          ON s.code = a.code
                    """,
                }
            ),
            node(
                {
                    "name": "industry_summary",
                    "sql": """
                        SELECT
                            sector_code,
                            any(sector_name) AS sector_name,
                            industry_group_code,
                            any(industry_group_name) AS industry_group_name,
                            industry_code,
                            any(industry_name) AS industry_name,
                            toInt32(count()) AS stock_count,
                            toInt64(sum(marcap)) AS total_marcap,
                            toInt64(sum(amount)) AS total_amount,
                            toFloat32(
                                if(
                                    sum(marcap) > 0,
                                    sum(toFloat64(marcap) * toFloat64(changes_ratio)) / sum(toFloat64(marcap)),
                                    0.0
                                )
                            ) AS weighted_changes_ratio,
                            toFloat32(avg(changes_ratio)) AS avg_changes_ratio,
                            toFloat32(
                                if(countIf(is_common = 1 AND rs > 0) > 0, avgIf(rs, is_common = 1 AND rs > 0), 0.0)
                            ) AS avg_rs,
                            toInt32(countIf(is_common = 1 AND rs >= 80)) AS rs_80_plus_count,
                            toInt32(countIf(is_common = 1 AND amount > 0 AND prev_high_52w > 0 AND close > prev_high_52w)) AS new_high_52w_count,
                            toInt32(countIf(changes_ratio > 0)) AS advancing_count,
                            toInt32(countIf(changes_ratio = 0)) AS unchanged_count,
                            toInt32(countIf(changes_ratio < 0)) AS declining_count,
                            arrayStringConcat(
                                arrayMap(
                                    x -> concat(x.1, '|', x.2, '|', toString(round(x.4, 2)), '|', toString(x.3)),
                                    arraySlice(
                                        arraySort(x -> -x.3, groupArray((name, code, marcap, changes_ratio))),
                                        1,
                                        2
                                    )
                                ),
                                ','
                            ) AS top_stocks
                        FROM joined_sector_stocks
                        GROUP BY sector_code, industry_group_code, industry_code
                        ORDER BY total_marcap DESC
                    """,
                }
            ),
        ],
        "output": {
            "sector_code": t.string(),
            "sector_name": t.string(),
            "industry_group_code": t.string(),
            "industry_group_name": t.string(),
            "industry_code": t.string(),
            "industry_name": t.string(),
            "stock_count": t.int32(),
            "total_marcap": t.int64(),
            "total_amount": t.int64(),
            "weighted_changes_ratio": t.float32(),
            "avg_changes_ratio": t.float32(),
            "avg_rs": t.float32(),
            "rs_80_plus_count": t.int32(),
            "new_high_52w_count": t.int32(),
            "advancing_count": t.int32(),
            "unchanged_count": t.int32(),
            "declining_count": t.int32(),
            "top_stocks": t.string(),
        },
        "tokens": [{"token": app_token, "scope": "READ"}],
    },
)
