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


@pytest.mark.parametrize(
    ("path", "expected_location"),
    [
        pytest.param("/stock", "/stock/rs", id="stock-root"),
        pytest.param("/rs", "/stock/rs", id="legacy-rs"),
        pytest.param("/rs?date=2026-06-28", "/stock/rs?date=2026-06-28", id="legacy-rs-with-date"),
    ],
)
def test_stock_redirects(client, path, expected_location):
    response = client.get(path, follow_redirects=False)

    assert response.status_code in (302, 307)
    assert response.headers["location"] == expected_location


def test_stock_rs_page_shell(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )

    response = client.get("/stock/rs")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    assert "/partials/stocks/rs" in response.text
    assert "2026-06-28" in response.text


@pytest.mark.parametrize(
    ("url", "expected_cache"),
    [
        pytest.param("/partials/stocks/rs?date=2026-06-28", DATED_PARTIAL_CACHE_HEADERS["Cache-Control"], id="dated"),
        pytest.param("/partials/stocks/rs", LATEST_PARTIAL_CACHE_HEADERS["Cache-Control"], id="latest"),
    ],
)
def test_stock_rs_partial_populated(client, monkeypatch, url, expected_cache):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )
    monkeypatch.setattr(
        tinybird.rs_leader_stocks,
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
                    "amount": 1_200_000_000_000,
                    "rs": 95.0,
                    "rs_1m": 96.0,
                    "rs_3m": 93.0,
                    "rs_6m": 88.0,
                    "rs_12m": 85.0,
                    "prev_high_52w": 84000,
                    "prev_high_all_time": 90000,
                }
            ]
        },
    )

    response = client.get(url, headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert response.headers["cache-control"] == expected_cache
    _assert_partial_purity(response.text)
    assert "삼성전자" in response.text


def test_stock_rs_partial_empty_uses_no_store(client, monkeypatch):
    monkeypatch.setattr(tinybird.rs_leader_stocks, "query", lambda params: {"data": []})

    response = client.get("/partials/stocks/rs?date=2026-06-28", headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert response.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    _assert_partial_purity(response.text)
