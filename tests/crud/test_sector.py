import pytest

from app.crud.sector import (
    get_sector_overview_data,
    get_sector_stocks_data,
    normalize_sector_market,
    parse_top_stocks,
)
from tinybird.client import tinybird


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (None, "ALL"),
        ("", "ALL"),
        ("kospi", "KOSPI"),
        ("  KOSDAQ  ", "KOSDAQ"),
        ("invalid", "ALL"),
    ],
)
def test_normalize_sector_market(raw, expected):
    assert normalize_sector_market(raw) == expected


def test_parse_top_stocks():
    parsed = parse_top_stocks("삼성전자|005930|-2.6,SK하이닉스|000660|3.15")
    assert parsed == [
        {"name": "삼성전자", "code": "005930", "changes_ratio": -2.6},
        {"name": "SK하이닉스", "code": "000660", "changes_ratio": 3.15},
    ]
    assert parse_top_stocks("") == []


def test_get_sector_overview_data_aggregates_sectors_and_kpis(monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-12-30"}]},
    )
    monkeypatch.setattr(
        tinybird.sector_overview,
        "query",
        lambda params: {
            "data": [
                {
                    "sector_code": "G45",
                    "sector_name": "IT",
                    "industry_group_code": "G4530",
                    "industry_group_name": "반도체와반도체장비",
                    "stock_count": 100,
                    "total_marcap": 2_000_000_000_000_000,
                    "total_amount": 5_000_000_000_000,
                    "weighted_changes_ratio": -2.0,
                    "avg_changes_ratio": 0.2,
                    "avg_rs": 45.0,
                    "rs_80_plus_count": 20,
                    "new_high_52w_count": 1,
                    "advancing_count": 55,
                    "unchanged_count": 5,
                    "declining_count": 40,
                    "top_stocks": "삼성전자|005930|-2.6,SK하이닉스|000660|-2.94",
                },
                {
                    "sector_code": "G35",
                    "sector_name": "건강관리",
                    "industry_group_code": "G3520",
                    "industry_group_name": "제약과생물공학",
                    "stock_count": 200,
                    "total_marcap": 300_000_000_000_000,
                    "total_amount": 1_500_000_000_000,
                    "weighted_changes_ratio": 4.98,
                    "avg_changes_ratio": 3.4,
                    "avg_rs": 68.5,
                    "rs_80_plus_count": 48,
                    "new_high_52w_count": 5,
                    "advancing_count": 180,
                    "unchanged_count": 4,
                    "declining_count": 16,
                    "top_stocks": "삼성바이오로직스|207940|8.59",
                },
            ]
        },
    )

    data = get_sector_overview_data(date_str="2026-12-30", market_name="ALL")

    assert data["has_data"] is True
    assert len(data["industries"]) == 2
    assert len(data["sectors"]) == 2
    assert data["sectors"][0]["sector_code"] == "G45"
    assert data["summary"]["top_rs_industry"]["industry_group_code"] == "G3520"
    assert data["summary"]["top_return_industry"]["industry_group_code"] == "G3520"
    assert data["summary"]["top_amount_industry"]["industry_group_code"] == "G4530"
    assert data["industries"][0]["top_stocks"][0]["name"] == "삼성전자"


def test_get_sector_stocks_data_formats_drawer_fields(monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-12-30"}]},
    )
    monkeypatch.setattr(
        tinybird.sector_stocks,
        "query",
        lambda params: {
            "data": [
                {
                    "name": "삼성전자",
                    "code": "005930",
                    "market": "KOSPI",
                    "sector_code": "G45",
                    "sector_name": "IT",
                    "industry_group_code": "G4530",
                    "industry_group_name": "반도체와반도체장비",
                    "industry_code": "278",
                    "industry_name": "반도체와반도체장비",
                    "wgt": 51.66,
                    "close": 180000,
                    "volume": 1000000,
                    "changes": 5000,
                    "changes_ratio": 2.86,
                    "marcap": 1_000_000_000_000_000,
                    "amount": 2_000_000_000_000,
                    "rs": 85.0,
                    "rs_1m": 90.0,
                    "rs_3m": 88.0,
                    "rs_6m": 80.0,
                    "rs_12m": 75.0,
                    "prev_high_52w": 175000,
                    "prev_high_all_time": 175000,
                }
            ]
        },
    )

    data = get_sector_stocks_data(date_str="2026-12-30", industry_group_code="G4530")

    assert data["total_count"] == 1
    assert data["sector_name"] == "IT"
    assert data["industry_group_name"] == "반도체와반도체장비"
    stock = data["stocks"][0]
    assert stock["is_52w_high"] is True
    assert stock["is_all_time_high"] is True
    assert stock["industry_code"] == "278"
    assert stock["industry_name"] == "반도체와반도체장비"
    assert len(data["stock_treemap_items"]) == 1
