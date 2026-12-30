from app.routes.views._cache import (
    DATED_PARTIAL_CACHE_HEADERS,
    NO_STORE_HEADERS,
    PAGE_CACHE_HEADERS,
)
from tinybird.client import tinybird


def _assert_partial_purity(html: str) -> None:
    lowered = html.lower()
    assert "<!doctype html>" not in lowered
    assert "<html" not in lowered
    assert "<head" not in lowered
    assert "<body" not in lowered


def test_stock_screener_page_shell_with_preset(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )

    response = client.get("/stock/screener?preset=minervini")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    assert "/partials/stocks/screener" in response.text
    assert "미너비니 트렌드" in response.text


def test_stock_screener_partial_populated_and_empty(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.screen_stocks,
        "query",
        lambda params: {
            "data": [
                {
                    "name": "삼성전자",
                    "code": "005930",
                    "market": "KOSPI",
                    "close": 85000,
                    "changes": 1500,
                    "changes_ratio": 1.8,
                    "marcap": 500_000_000_000_000,
                    "amount": 1_500_000_000_000,
                    "rs": 92.0,
                    "rs_1m": 95.0,
                    "rs_3m": 90.0,
                    "rs_6m": 85.0,
                    "ma60": 80000,
                    "ma120": 75000,
                    "ma240": 70000,
                    "prev_high_52w": 84000,
                    "prev_high_all_time": 90000,
                }
            ]
        },
    )

    res_ok = client.get(
        "/partials/stocks/screener?date=2026-06-28&preset=minervini",
        headers={"HX-Request": "true"},
    )
    assert res_ok.status_code == 200
    assert res_ok.headers["cache-control"] == DATED_PARTIAL_CACHE_HEADERS["Cache-Control"]
    _assert_partial_purity(res_ok.text)
    assert "삼성전자" in res_ok.text

    monkeypatch.setattr(tinybird.screen_stocks, "query", lambda params: {"data": []})
    res_empty = client.get(
        "/partials/stocks/screener?date=2026-06-28&q=없는종목",
        headers={"HX-Request": "true"},
    )
    assert res_empty.status_code == 200
    assert res_empty.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    _assert_partial_purity(res_empty.text)
