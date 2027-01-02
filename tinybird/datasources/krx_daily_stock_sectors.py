from tinybird_sdk import define_datasource, engine, t
from tinybird.tokens import app_token, ingest_token

krx_daily_stock_sectors = define_datasource(
    "krx_daily_stock_sectors",
    {
        "description": "Daily point-in-time stock sector, industry group, and industry classifications (e.g., WICS)",
        "schema": {
            "date": t.date(),
            "code": t.string(),
            "name": t.string(),
            "source": t.string(),
            "sector_code": t.string(),
            "sector_name": t.string(),
            "industry_group_code": t.string(),
            "industry_group_name": t.string(),
            "industry_code": t.string().default(""),
            "industry_name": t.string().default(""),
            "wgt": t.float32(),
        },
        "engine": engine.merge_tree({
            "sorting_key": ["date", "source", "sector_code", "industry_group_code", "code"],
            "partition_key": "toYYYYMM(date)",
        }),
        "tokens": [
            {"token": app_token, "scope": "READ"},
            {"token": ingest_token, "scope": "APPEND"},
        ],
    },
)
