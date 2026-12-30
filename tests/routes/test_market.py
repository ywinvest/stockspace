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


def test_root_redirects_to_market(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code in (302, 307)
    assert response.headers["location"] == "/market"


def test_market_page_shell_renders_htmx_trigger_and_cache_header(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )

    response = client.get("/market")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    assert "/partials/markets/status" in response.text
    assert "2026-06-28" in response.text


@pytest.mark.parametrize(
    ("query_url", "expected_cache_header"),
    [
        pytest.param(
            "/partials/markets/status?date=2026-06-28",
            DATED_PARTIAL_CACHE_HEADERS["Cache-Control"],
            id="dated-request",
        ),
        pytest.param(
            "/partials/markets/status",
            LATEST_PARTIAL_CACHE_HEADERS["Cache-Control"],
            id="latest-request",
        ),
    ],
)
def test_market_status_partial_renders_pure_fragment_and_cache_headers(
    client, monkeypatch, query_url, expected_cache_header
):
    def fake_indices_query(params):
        close = 2800.0 if params["market_name"] == "KOSPI" else 850.0
        return {
            "data": [
                {"date": "2026-06-28", "close": close, "change": 1.1, "ma5": close - 10, "ma20": close - 20, "adx": 27.0, "di": 1},
                {"date": "2026-06-27", "close": close - 15, "change": 0.5, "ma5": close - 20, "ma20": close - 30, "adx": 26.0, "di": 1},
            ]
        }

    def fake_top_rs_query(params):
        return {
            "data": [
                {
                    "name": "삼성전자",
                    "code": "005930",
                    "close": 84500.0,
                    "changes_ratio": 2.5,
                    "marcap": 500_000_000_000_000,
                    "amount": 1_500_000_000_000,
                    "rs": 98.5,
                    "prev_high_52w": 84000.0,
                    "prev_high_all_time": 90000.0,
                }
            ]
        }

    monkeypatch.setattr(tinybird.latest_market_indices, "query", fake_indices_query)
    monkeypatch.setattr(tinybird.top_rs_stocks, "query", fake_top_rs_query)

    response = client.get(query_url, headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == expected_cache_header
    _assert_partial_purity(response.text)
    assert "KOSPI" in response.text
    assert "KOSDAQ" in response.text
    assert "삼성전자" in response.text


def test_market_status_partial_empty_data_uses_no_store(client, monkeypatch):
    monkeypatch.setattr(tinybird.latest_market_indices, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.latest_rs_date, "query", lambda *args, **kwargs: {"data": []})

    response = client.get("/partials/markets/status", headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert response.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    _assert_partial_purity(response.text)
    assert "표시할 데이터가 없습니다" in response.text
    assert "휴장일이거나 아직 시세 데이터가 반영되지 않았습니다." in response.text


def test_market_status_partial_missing_date_renders_unified_no_data_state(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {
            "data": [
                {"date": "2026-01-30", "close": 2500.0, "change": 0.01, "ma5": 2490.0, "ma20": 2450.0, "adx": 25.0, "di": 1}
            ]
        },
    )

    response = client.get(
        "/partials/markets/status?date=2026-02-01",
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert response.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    _assert_partial_purity(response.text)
    assert "2026-02-01 데이터가 없습니다" in response.text
    assert 'data-select-date="2026-01-30"' in response.text


def test_market_ranking_page_shell(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )

    response = client.get("/market/ranking?tab=AMOUNT&market=kospi")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    assert "/partials/markets/ranking" in response.text


def test_market_ranking_partial_populated_and_empty(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.market_ranking_stocks,
        "query",
        lambda params: {
            "data": [
                {
                    "name": "SK하이닉스",
                    "code": "000660",
                    "market": "KOSPI",
                    "close": 240000,
                    "volume": 5_000_000,
                    "changes": 10000,
                    "changes_ratio": 4.3,
                    "marcap": 150_000_000_000_000,
                    "amount": 1_800_000_000_000,
                    "rs": 97.0,
                    "prev_high_52w": 230000,
                    "prev_high_all_time": 235000,
                }
            ]
        },
    )

    res_ok = client.get("/partials/markets/ranking?date=2026-06-28&tab=rs&market=ALL")
    assert res_ok.status_code == 200
    assert res_ok.headers["cache-control"] == DATED_PARTIAL_CACHE_HEADERS["Cache-Control"]
    _assert_partial_purity(res_ok.text)
    assert "SK하이닉스" in res_ok.text

    monkeypatch.setattr(tinybird.market_ranking_stocks, "query", lambda params: {"data": []})
    res_empty = client.get("/partials/markets/ranking?date=2026-06-28")
    assert res_empty.status_code == 200
    assert res_empty.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    _assert_partial_purity(res_empty.text)

