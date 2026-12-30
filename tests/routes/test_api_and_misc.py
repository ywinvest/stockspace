import pytest

from app.routes.views._cache import (
    DATED_PARTIAL_CACHE_HEADERS,
    LATEST_PARTIAL_CACHE_HEADERS,
    NO_STORE_HEADERS,
    PAGE_CACHE_HEADERS,
    select_partial_cache_headers,
)
from tinybird.client import tinybird


def _assert_partial_purity(html: str) -> None:
    lowered = html.lower()
    assert "<!doctype html>" not in lowered
    assert "<html" not in lowered
    assert "<head" not in lowered
    assert "<body" not in lowered


def test_api_v1_health(client):
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.parametrize(
    ("date", "has_data", "expected"),
    [
        pytest.param("2026-06-28", True, DATED_PARTIAL_CACHE_HEADERS, id="dated-with-data"),
        pytest.param(None, True, LATEST_PARTIAL_CACHE_HEADERS, id="latest-with-data"),
        pytest.param("2026-06-28", False, NO_STORE_HEADERS, id="dated-empty"),
        pytest.param(None, False, NO_STORE_HEADERS, id="latest-empty"),
    ],
)
def test_select_partial_cache_headers(date, has_data, expected):
    assert select_partial_cache_headers(date, has_data=has_data) == expected


@pytest.mark.parametrize("path", ["/sector", "/strategy"])
def test_coming_soon_pages(client, path):
    response = client.get(path)

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]


@pytest.mark.parametrize(
    "tab_key",
    ["sector", "strategy", "market", "ranking", "rs", "new_highs", "screener"],
)
def test_page_shell_partials_return_pure_fragments(client, monkeypatch, tab_key):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-06-28"}]},
    )

    response = client.get(f"/partials/shells/{tab_key}")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    _assert_partial_purity(response.text)


def test_unknown_shell_tab_returns_404(client):
    response = client.get("/partials/shells/nonexistent")

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown shell tab"


@pytest.mark.parametrize("enabled", [False, True], ids=["non-prod", "production"])
def test_vercel_analytics_script_only_rendered_in_production(client, monkeypatch, enabled):
    from app.deps import templates

    monkeypatch.setitem(templates.env.globals, "vercel_analytics_enabled", enabled)

    response = client.get("/sector")

    assert response.status_code == 200
    assert ("/_vercel/insights/script.js" in response.text) is enabled
    assert ("window.va" in response.text) is enabled

