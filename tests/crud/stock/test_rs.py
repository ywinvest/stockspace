import pytest

from app.crud.stock.rs import (
    RS_LEADER_MIN_SCORE,
    build_rs_dashboard_context,
    enrich_rs_leader_row,
    get_rs_dashboard_data,
)
from tinybird.client import tinybird


@pytest.mark.parametrize(
    ("rs", "rs_1m", "rs_3m", "rs_6m", "expected_accel"),
    [
        pytest.param(85.0, 95.0, 90.0, 80.0, True, id="accelerating"),
        pytest.param(79.9, 95.0, 90.0, 80.0, False, id="below-min-rs"),
        pytest.param(85.0, 95.0, 90.0, 0.0, False, id="zero-6m-rs"),
        pytest.param(85.0, 90.0, 90.0, 80.0, False, id="not-strictly-increasing"),
    ],
)
def test_enrich_rs_leader_row_acceleration_flag(rs, rs_1m, rs_3m, rs_6m, expected_accel):
    row = {
        "name": "테스트종목",
        "code": "000001",
        "market": "KOSPI",
        "close": 10000,
        "amount": 5_000_000_000,
        "marcap": 200_000_000_000,
        "rs": rs,
        "rs_1m": rs_1m,
        "rs_3m": rs_3m,
        "rs_6m": rs_6m,
        "rs_12m": 75.0,
    }
    item = enrich_rs_leader_row(row, "2026-06-28", rs_rank=1)

    assert item["is_rs_accelerating"] is expected_accel
    assert item["rs_rank"] == 1
    assert item["market"] == "KOSPI"
    assert item["drawer_payload"]["code"] == "000001"


def test_build_rs_dashboard_context_computes_kpis():
    raw_stocks = [
        {
            "name": "삼성전자",
            "code": "005930",
            "market": "KOSPI",
            "close": 85000,
            "amount": 1_000_000_000,
            "marcap": 500_000_000_000_000,
            "rs": 95.0,
            "rs_1m": 96.0,
            "rs_3m": 92.0,
            "rs_6m": 85.0,
        },
        {
            "name": "에코프로",
            "code": "086520",
            "market": "KOSDAQ GLOBAL",
            "close": 95000,
            "amount": 1_000_000_000,
            "marcap": 20_000_000_000_000,
            "rs": 88.0,
            "rs_1m": 80.0,
            "rs_3m": 85.0,
            "rs_6m": 90.0,
        },
    ]

    ctx = build_rs_dashboard_context("2026-06-28", raw_stocks)

    assert ctx["date"] == "2026-06-28"
    assert len(ctx["stocks"]) == 2
    assert ctx["kpi"] == {
        "rs80_count": 2,
        "rs_accel_count": 1,
        "rs_accel_pct": 50.0,
        "kospi_rs80_count": 1,
        "kosdaq_rs80_count": 1,
        "kospi_accel_count": 1,
        "kosdaq_accel_count": 0,
    }


def test_build_rs_dashboard_context_empty():
    ctx = build_rs_dashboard_context(None, [])
    assert ctx == {
        "date": "",
        "stocks": [],
        "kpi": None,
        "is_no_data_date": True,
        "fallback_date": None,
    }


def test_get_rs_dashboard_data_forwards_params_and_handles_error(monkeypatch):
    captured = {}

    def fake_query(params):
        captured.update(params)
        return {
            "data": [
                {"name": "삼성전자", "code": "005930", "market": "KOSPI", "close": 85000, "rs": 92.0}
            ]
        }

    monkeypatch.setattr(tinybird.rs_leader_stocks, "query", fake_query)
    ctx = get_rs_dashboard_data(date_str="2026-06-28")

    assert captured == {"target_date": "2026-06-28", "min_rs": RS_LEADER_MIN_SCORE}
    assert len(ctx["stocks"]) == 1
    assert ctx["is_no_data_date"] is False

    monkeypatch.setattr(
        tinybird.rs_leader_stocks,
        "query",
        lambda params: (_ for _ in ()).throw(RuntimeError("tinybird down")),
    )
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {"data": [{"date": "2026-06-26"}]},
    )
    err_ctx = get_rs_dashboard_data(date_str="2026-06-28")
    assert err_ctx == {
        "date": "2026-06-28",
        "stocks": [],
        "kpi": None,
        "is_no_data_date": True,
        "fallback_date": "2026-06-26",
    }
