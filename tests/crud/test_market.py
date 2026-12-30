import pytest

import market
from app.crud.market import (
    format_market_cap,
    format_volume,
    get_market_dashboard_data,
    get_market_ranking_data,
    get_market_status,
    normalize_ranking_params,
)
from tinybird.client import tinybird


@pytest.mark.parametrize(
    ("marcap", "expected"),
    [
        pytest.param(None, "정보없음", id="none"),
        pytest.param(0, "정보없음", id="zero"),
        pytest.param(500_000_000_000, "5000억", id="hundred-billions"),
        pytest.param(1_500_000_000_000, "1.5조", id="trillions"),
    ],
)
def test_format_market_cap(marcap, expected):
    assert format_market_cap(marcap) == expected


@pytest.mark.parametrize(
    ("volume", "expected"),
    [
        pytest.param(None, "-", id="none"),
        pytest.param(0, "-", id="zero"),
        pytest.param(9_500, "9,500", id="under-10k"),
        pytest.param(125_000, "12.5만", id="tens-of-thousands"),
        pytest.param(15_000_000, "1,500만", id="over-10m"),
        pytest.param(250_000_000, "2.5억", id="hundreds-of-millions"),
    ],
)
def test_format_volume(volume, expected):
    assert format_volume(volume) == expected


@pytest.mark.parametrize(
    ("tab", "market_name", "expected"),
    [
        pytest.param(None, None, ("rs", "ALL"), id="defaults"),
        pytest.param("AMOUNT", "kospi", ("amount", "KOSPI"), id="case-normalized"),
        pytest.param("invalid", "unknown", ("rs", "ALL"), id="invalid-fallback"),
    ],
)
def test_normalize_ranking_params(tab, market_name, expected):
    assert normalize_ranking_params(tab, market_name) == expected


@pytest.mark.parametrize(
    ("ma20_up", "adx", "di", "ma5_up", "expected"),
    [
        pytest.param(True, 25.0, True, True, "green", id="green-boundary"),
        pytest.param(True, 24.9, True, True, "yellow", id="yellow-adx-below-25"),
        pytest.param(True, 30.0, True, False, "yellow", id="yellow-ma5-down"),
        pytest.param(True, 19.9, True, True, "red", id="red-adx-below-20"),
        pytest.param(False, 30.0, True, True, "red", id="red-ma20-down"),
        pytest.param(True, 30.0, False, True, "red", id="red-di-false"),
    ],
)
def test_market_get_signal(ma20_up, adx, di, ma5_up, expected):
    assert market.get_signal(ma20_up, adx, di, ma5_up) == expected


def test_get_market_status_transition_and_params(monkeypatch):
    captured_params = {}

    def fake_query(params):
        captured_params.update(params)
        return {
            "data": [
                {"date": "2026-06-28", "close": 2800.0, "change": 1.25, "ma5": 2750.0, "ma20": 2700.0, "adx": 28.0, "di": 1},
                {"date": "2026-06-27", "close": 2765.0, "change": 0.4, "ma5": 2740.0, "ma20": 2700.0, "adx": 22.0, "di": 1},
            ]
        }

    monkeypatch.setattr(tinybird.latest_market_indices, "query", fake_query)

    result = get_market_status("KOSPI", date_str="2026-06-28")

    assert captured_params == {"market_name": "KOSPI", "limit": 2, "target_date": "2026-06-28"}
    assert result["signal"] == "green"
    assert result["status_msg"] == "주의🟡 ➡ 양호🟢 전환"
    assert result["close"] == pytest.approx(2800.0)
    assert result["change"] == pytest.approx(1.25)
    assert result["date"] == "2026-06-28"


def test_get_market_status_insufficient_rows(monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {"data": [{"date": "2026-06-28", "close": 2800.0}]},
    )

    result = get_market_status("KOSPI")

    assert result["status_msg"] == "데이터 부족"
    assert result["signal"] == "red"
    assert result["close"] == pytest.approx(0.0)
    assert result["date"] is None


def test_get_market_status_handles_tinybird_exception(monkeypatch):
    def broken_query(params):
        raise RuntimeError("Tinybird timeout")

    monkeypatch.setattr(tinybird.latest_market_indices, "query", broken_query)

    result = get_market_status("KOSDAQ")

    assert result["signal"] == "red"
    assert result["signal_text"] == "실패"
    assert "Tinybird timeout" in result["status_msg"]


def test_get_market_dashboard_data_returns_no_data_state_when_empty(monkeypatch):
    monkeypatch.setattr(tinybird.latest_market_indices, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.latest_rs_date, "query", lambda *args, **kwargs: {"data": []})

    result = get_market_dashboard_data()

    assert result["has_data"] is False
    assert result["is_no_data_date"] is True
    assert result["latest_date"] == ""
    assert result["fallback_date"] is None
    assert result["kospi"] is None
    assert result["kosdaq"] is None
    assert result["kospi_rs_top5"] == []
    assert result["kosdaq_rs_top5"] == []


def test_get_market_dashboard_data_detects_missing_date_and_provides_fallback(monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {
            "data": [
                {"date": "2026-01-30", "close": 2500.0, "change": 0.01, "ma5": 2490.0, "ma20": 2450.0, "adx": 25.0, "di": 1}
            ]
        },
    )

    result = get_market_dashboard_data(date_str="2026-02-01")

    assert result["has_data"] is False
    assert result["is_no_data_date"] is True
    assert result["latest_date"] == "2026-02-01"
    assert result["fallback_date"] == "2026-01-30"
    assert result["kospi"] is None
    assert result["kosdaq"] is None


def test_get_market_ranking_data_forwards_params_and_formats_rows(monkeypatch):
    captured = {}

    def fake_ranking_query(params):
        captured.update(params)
        return {
            "data": [
                {
                    "name": "삼성전자",
                    "code": "005930",
                    "market": "KOSPI",
                    "close": 85000,
                    "volume": 12_000_000,
                    "changes": 2000,
                    "changes_ratio": 2.4,
                    "marcap": 500_000_000_000_000,
                    "amount": 1_200_000_000_000,
                    "rs": 95.0,
                    "rs_1m": 96.0,
                    "rs_3m": 94.0,
                    "rs_6m": 90.0,
                    "rs_12m": 88.0,
                    "prev_high_52w": 84000,
                    "prev_high_all_time": 90000,
                },
                {
                    "name": "에코프로",
                    "code": "086520",
                    "market": "KOSDAQ GLOBAL",
                    "close": 95000,
                    "volume": 0,
                    "changes": -500,
                    "changes_ratio": -0.5,
                    "marcap": 0,
                    "amount": 0,
                    "rs": 82.0,
                    "prev_high_52w": 100000,
                    "prev_high_all_time": 120000,
                },
            ]
        }

    monkeypatch.setattr(tinybird.market_ranking_stocks, "query", fake_ranking_query)

    result = get_market_ranking_data(date_str="2026-06-28", tab="AMOUNT", market_name="kospi", limit=20)

    assert captured == {
        "target_date": "2026-06-28",
        "metric": "amount",
        "market_name": "KOSPI",
        "limit": 20,
    }
    assert result["tab"] == "amount"
    assert result["market"] == "KOSPI"
    assert len(result["stocks"]) == 2
    first, second = result["stocks"]
    assert first["rank"] == 1
    assert first["market"] == "KOSPI"
    assert first["volume_formatted"] == "1,200만"
    assert first["is_52w_high"] is True
    assert first["is_all_time_high"] is False
    assert first["drawer_payload"]["is_52w_high"] == "true"
    assert second["market"] == "KOSDAQ"
    assert second["marcap_formatted"] == "-"
    assert second["amount_formatted"] == "-"
    assert second["volume_formatted"] == "-"


def test_get_market_ranking_data_handles_exception(monkeypatch):
    def broken_query(params):
        raise RuntimeError("ranking error")

    monkeypatch.setattr(tinybird.market_ranking_stocks, "query", broken_query)

    result = get_market_ranking_data(date_str="2026-06-28")

    assert result["stocks"] == []
    assert result["date"] == "2026-06-28"

