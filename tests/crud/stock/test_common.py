import pytest

from app.crud.stock import (
    build_drawer_payload,
    compute_breakout_metrics,
    get_latest_rs_date,
)
from tinybird.client import tinybird


def test_get_latest_rs_date_returns_date(monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )
    assert get_latest_rs_date() == "2026-06-28"


@pytest.mark.parametrize(
    "behavior",
    [
        pytest.param(lambda *args, **kwargs: {"data": []}, id="empty-data"),
        pytest.param(lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("boom")), id="exception"),
    ],
)
def test_get_latest_rs_date_returns_none_on_empty_or_error(monkeypatch, behavior):
    monkeypatch.setattr(tinybird.latest_rs_date, "query", behavior)
    assert get_latest_rs_date() is None


@pytest.mark.parametrize(
    ("close", "amount", "prev_52w", "prev_ath", "exp_52w", "exp_ath", "exp_pct_52w", "exp_pct_ath"),
    [
        pytest.param(100, 1000, 100, 100, False, False, 0.0, 0.0, id="equal-not-breakout"),
        pytest.param(110, 1000, 100, 120, True, False, 10.0, -8.333333, id="52w-high-only"),
        pytest.param(150, 1000, 100, 120, True, True, 50.0, 25.0, id="both-52w-and-ath"),
        pytest.param(150, 0, 100, 120, False, False, 50.0, 25.0, id="zero-amount-blocks-breakout"),
        pytest.param(None, None, None, None, False, False, 0.0, 0.0, id="none-inputs"),
    ],
)
def test_compute_breakout_metrics(
    close, amount, prev_52w, prev_ath, exp_52w, exp_ath, exp_pct_52w, exp_pct_ath
):
    result = compute_breakout_metrics(close, amount, prev_52w, prev_ath)

    assert result["is_52w_high"] is exp_52w
    assert result["is_all_time_high"] is exp_ath
    assert result["pct_from_52w_high"] == pytest.approx(exp_pct_52w, rel=1e-4)
    assert result["pct_from_all_time_high"] == pytest.approx(exp_pct_ath, rel=1e-4)


def test_build_drawer_payload_formats_booleans_and_decimals():
    payload = build_drawer_payload(
        {
            "name": "삼성전자",
            "code": "005930",
            "market": "KOSPI",
            "close": 85000,
            "changes_ratio": 2.5,
            "marcap": 500_000_000_000_000,
            "amount": 1_500_000_000_000,
            "rs": 95.0,
            "rs_1m": 96.0,
            "rs_3m": 94.0,
            "rs_6m": 90.0,
            "rs_12m": 88.0,
            "prev_high_52w": 84000,
            "prev_high_all_time": 90000,
            "is_52w_high": True,
            "is_all_time_high": False,
            "pct_from_52w_high": 1.190476,
            "pct_from_all_time_high": -5.555555,
        }
    )

    assert payload["name"] == "삼성전자"
    assert payload["code"] == "005930"
    assert payload["is_52w_high"] == "true"
    assert payload["is_all_time_high"] == "false"
    assert payload["pct_from_52w_high"] == "1.19"
    assert payload["pct_from_all_time_high"] == "-5.56"
