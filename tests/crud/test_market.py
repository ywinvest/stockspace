import pytest

import market
from app.crud.market import (
    format_market_cap,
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
