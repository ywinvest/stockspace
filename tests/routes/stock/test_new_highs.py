import pytest

from app.routes.views._cache import (
    DATED_PARTIAL_CACHE_HEADERS,
    LATEST_PARTIAL_CACHE_HEADERS,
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


def test_stock_new_highs_page_shell(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )

    response = client.get("/stock/new-highs")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    assert "/partials/stocks/new-highs" in response.text
    assert "2026-06-28" in response.text


@pytest.mark.parametrize(
    ("url", "expected_cache"),
    [
        pytest.param("/partials/stocks/new-highs?date=2026-06-28", DATED_PARTIAL_CACHE_HEADERS["Cache-Control"], id="dated"),
        pytest.param("/partials/stocks/new-highs", LATEST_PARTIAL_CACHE_HEADERS["Cache-Control"], id="latest"),
    ],
)
def test_stock_new_highs_partial_populated(client, monkeypatch, url, expected_cache):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )
    monkeypatch.setattr(
        tinybird.new_high_stocks,
        "query",
        lambda params: {
            "data": [
                {
                    "name": "SK하이닉스",
                    "code": "000660",
                    "market": "KOSPI",
                    "close": 240000,
                    "changes": 8000,
                    "changes_ratio": 3.4,
                    "marcap": 150_000_000_000_000,
                    "amount": 2_000_000_000_000,
                    "rs": 97.5,
                    "prev_high_52w": 225000,
                    "prev_high_all_time": 230000,
                }
            ]
        },
    )
    monkeypatch.setattr(
        tinybird.new_high_breadth_history,
        "query",
        lambda params: {
            "data": [
                {"date": "2026-06-27", "high_52w_count": 8, "ath_count": 2},
                {"date": "2026-06-28", "high_52w_count": 12, "ath_count": 3},
            ]
        },
    )

    response = client.get(url, headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert response.headers["cache-control"] == expected_cache
    _assert_partial_purity(response.text)
    assert "SK하이닉스" in response.text


def test_stock_new_highs_partial_empty_uses_no_store(client, monkeypatch):
    monkeypatch.setattr(tinybird.new_high_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.new_high_breadth_history, "query", lambda params: {"data": []})

    response = client.get("/partials/stocks/new-highs?date=2026-06-28", headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert response.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    _assert_partial_purity(response.text)
