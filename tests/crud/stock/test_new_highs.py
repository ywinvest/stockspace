import pytest

from app.crud.stock.new_highs import (
    BREADTH_HISTORY_DAYS,
    build_new_highs_dashboard_context,
    enrich_new_high_row,
    get_new_highs_dashboard_data,
)
from tinybird.client import tinybird


def test_enrich_new_high_row_selects_ath_or_52w_reference():
    ath_item = enrich_new_high_row(
        {
            "name": "SK하이닉스",
            "code": "000660",
            "market": "KOSPI",
            "close": 240000,
            "amount": 2_000_000_000_000,
            "marcap": 150_000_000_000_000,
            "prev_high_52w": 220000,
            "prev_high_all_time": 230000,
        },
        "2026-06-28",
    )
    assert ath_item["is_all_time_high"] is True
    assert ath_item["ref_high"] == 230000
    assert ath_item["ref_pct"] == pytest.approx((240000 - 230000) / 230000 * 100.0)

    w52_item = enrich_new_high_row(
        {
            "name": "삼성전자",
            "code": "005930",
            "market": "KOSPI",
            "close": 85000,
            "amount": 1_000_000_000_000,
            "marcap": 500_000_000_000_000,
            "prev_high_52w": 80000,
            "prev_high_all_time": 96800,
        },
        "2026-06-28",
    )
    assert w52_item["is_52w_high"] is True
    assert w52_item["is_all_time_high"] is False
    assert w52_item["ref_high"] == 80000


def test_build_new_highs_dashboard_context_filters_sorts_and_computes_delta():
    raw_stocks = [
        # Non-breakout row should be filtered out
        {"name": "미돌파", "code": "000001", "market": "KOSPI", "close": 100, "amount": 5000, "prev_high_52w": 110, "prev_high_all_time": 120, "rs": 90.0},
        # Smaller amount 52w breakout
        {"name": "소형돌파", "code": "000002", "market": "KOSDAQ", "close": 120, "amount": 1000, "prev_high_52w": 100, "prev_high_all_time": 150, "rs": 85.0},
        # Larger amount ATH breakout should sort first
        {"name": "대형돌파", "code": "000003", "market": "KOSPI", "close": 200, "amount": 9000, "prev_high_52w": 150, "prev_high_all_time": 180, "rs": 95.0},
    ]
    raw_history = [
        {"date": "2026-06-27", "high_52w_count": 10, "ath_count": 2},
        {"date": "2026-06-28", "high_52w_count": 15, "ath_count": 4},
    ]

    ctx = build_new_highs_dashboard_context("2026-06-28", raw_stocks, raw_history)

    assert [s["code"] for s in ctx["stocks"]] == ["000003", "000002"]
    assert ctx["counts"] == {"high_52w": 2, "ath": 1}
    assert ctx["kpi"]["prev_day_52w_delta"] == 5
    assert ctx["kpi"]["kospi_52w_count"] == 1
    assert ctx["kpi"]["kosdaq_52w_count"] == 1
    assert ctx["kpi"]["kospi_ath_count"] == 1
    assert ctx["kpi"]["kosdaq_ath_count"] == 0
    assert ctx["breadth_history"][0]["short_date"] == "06-27"


def test_build_new_highs_dashboard_context_no_date():
    ctx = build_new_highs_dashboard_context(None, [], [])
    assert ctx == {
        "date": "",
        "stocks": [],
        "counts": {"high_52w": 0, "ath": 0},
        "kpi": None,
        "breadth_history": [],
        "is_no_data_date": True,
        "fallback_date": None,
    }


def test_get_new_highs_dashboard_data_forwards_params_and_survives_errors(monkeypatch):
    stock_params = {}
    history_params = {}

    def fake_stocks(params):
        stock_params.update(params)
        return {"data": []}

    def fake_history(params):
        history_params.update(params)
        raise RuntimeError("history timeout")

    monkeypatch.setattr(tinybird.new_high_stocks, "query", fake_stocks)
    monkeypatch.setattr(tinybird.new_high_breadth_history, "query", fake_history)
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {"data": [{"date": "2026-06-28"}]},
    )

    ctx = get_new_highs_dashboard_data(date_str="2026-06-28")

    assert stock_params == {"target_date": "2026-06-28"}
    assert history_params == {"target_date": "2026-06-28", "days": BREADTH_HISTORY_DAYS}
    assert ctx["date"] == "2026-06-28"
    assert ctx["breadth_history"] == []
    assert ctx["kpi"]["prev_day_52w_delta"] is None
    assert ctx["is_no_data_date"] is False


def test_get_new_highs_dashboard_data_detects_missing_data_date(monkeypatch):
    monkeypatch.setattr(tinybird.new_high_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {"data": [{"date": "2026-01-30"}]},
    )

    ctx = get_new_highs_dashboard_data(date_str="2026-02-01")

    assert ctx["date"] == "2026-02-01"
    assert ctx["kpi"] is None
    assert ctx["is_no_data_date"] is True
    assert ctx["fallback_date"] == "2026-01-30"
