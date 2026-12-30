import pytest

from app.crud.stock.screener import (
    get_screener_data,
    matches_stock_query,
    normalize_screener_params,
)
from tinybird.client import tinybird


def test_normalize_screener_params_defaults_to_over2000_marcap():
    params = normalize_screener_params()
    assert params["market"] == "ALL"
    assert params["marcap"] == "over2000"
    assert params["preset"] == ""


def test_normalize_screener_params_applies_preset_when_no_explicit_filter():
    params = normalize_screener_params(preset="minervini")
    assert params["preset"] == "minervini"
    assert params["min_rs"] == "80"
    assert params["ma_trend"] == "stage2"
    assert params["ma_rising"] == "ma240"
    assert params["new_high"] == "within_25"
    assert params["from_52w_low"] == "above_30"
    assert params["marcap"] == ""


def test_normalize_screener_params_explicit_filter_overrides_preset_and_sanitizes():
    params = normalize_screener_params(
        q="  " + "A" * 50,
        market="kosdaq",
        min_rs="999",
        rs_accel="true",
        ma_trend="INVALID",
        preset="unknown_preset",
    )
    assert len(params["q"]) == 40
    assert params["market"] == "KOSDAQ"
    assert params["min_rs"] == ""
    assert params["rs_accel"] == "1"
    assert params["ma_trend"] == ""
    assert params["preset"] == ""


@pytest.mark.parametrize(
    ("name", "code", "query", "expected"),
    [
        pytest.param("삼성전자", "005930", "", True, id="empty-query"),
        pytest.param("삼성전자", "005930", "삼성", True, id="substring-name"),
        pytest.param("삼성전자", "005930", "0059", True, id="substring-code"),
        pytest.param("SK하이닉스", "000660", "sk하", True, id="case-insensitive"),
        pytest.param("삼성전자", "005930", "ㅅㅅㅈㅈ", True, id="pure-chosung"),
        pytest.param("삼성전자", "005930", "삼성ㅈㅈ", True, id="mixed-hangul-chosung"),
        pytest.param("SK하이닉스", "000660", "skㅎㅇ", True, id="mixed-ascii-chosung"),
        pytest.param("삼성전자", "005930", "ㅅㅅㅈㅈㅎ", False, id="query-longer-than-name"),
        pytest.param("삼성전자", "005930", "ㅋㅋㅇ", False, id="chosung-mismatch"),
    ],
)
def test_matches_stock_query(name, code, query, expected):
    assert matches_stock_query(name, code, query) is expected


def test_get_screener_data_chosung_filter_and_market_counts(monkeypatch):
    captured = {}

    def fake_screen_query(params):
        captured.update(params)
        return {
            "data": [
                {
                    "name": "삼성전자",
                    "code": "005930",
                    "market": "KOSPI",
                    "close": 85000,
                    "amount": 1_500_000_000_000,
                    "marcap": 500_000_000_000_000,
                    "rs": 92.0,
                    "rs_1m": 95.0,
                    "rs_3m": 90.0,
                    "rs_6m": 85.0,
                    "ma60": 80000,
                    "ma120": 75000,
                    "ma240": 70000,
                    "prev_high_52w": 84000,
                    "prev_high_all_time": 90000,
                },
                {
                    "name": "삼성바이오로직스",
                    "code": "207940",
                    "market": "KOSPI",
                    "close": 800000,
                    "amount": 100_000_000_000,
                    "marcap": 55_000_000_000_000,
                    "rs": 81.0,
                    "ma60": 790000,
                    "ma120": 800000,
                    "ma240": 810000,
                },
                {
                    "name": "셀트리온",
                    "code": "068270",
                    "market": "KOSDAQ",
                    "close": 180000,
                    "amount": 200_000_000_000,
                    "marcap": 35_000_000_000_000,
                    "rs": 85.0,
                },
            ]
        }

    monkeypatch.setattr(tinybird.screen_stocks, "query", fake_screen_query)

    filters = normalize_screener_params(q="ㅅㅅㅈㅈ", market="KOSPI", min_rs="80")
    result = get_screener_data(date_str="2026-06-28", filters=filters)

    # Chosung query is filtered in Python rather than sent as SQL search_query
    assert "search_query" not in captured
    assert captured["min_rs"] == 80.0
    assert result["market_counts"] == {"ALL": 1, "KOSPI": 1, "KOSDAQ": 0}
    assert len(result["stocks"]) == 1
    item = result["stocks"][0]
    assert item["code"] == "005930"
    assert item["is_stage2"] is True
    assert item["is_rs_accelerating"] is True
    assert item["is_52w_high"] is True


def test_get_screener_data_handles_exception(monkeypatch):
    monkeypatch.setattr(
        tinybird.screen_stocks,
        "query",
        lambda params: (_ for _ in ()).throw(RuntimeError("screen error")),
    )

    result = get_screener_data(date_str="2026-06-28")
    assert result["stocks"] == []
    assert result["market_counts"] == {"ALL": 0, "KOSPI": 0, "KOSDAQ": 0}
