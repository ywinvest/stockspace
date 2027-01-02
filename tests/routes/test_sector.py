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


def test_sector_page_shell_renders_htmx_trigger_and_date_selector(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-12-30"}]},
    )

    response = client.get("/sector")

    assert response.status_code == 200
    assert response.headers["cache-control"] == PAGE_CACHE_HEADERS["Cache-Control"]
    assert "/partials/sectors/overview?date=2026-12-30" in response.text
    assert 'id="domain-date-input"' in response.text
    assert "sector_treemap.js" in response.text


def test_sector_overview_partial_populated_and_empty(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-12-30"}]},
    )
    monkeypatch.setattr(
        tinybird.sector_overview,
        "query",
        lambda params: {
            "data": [
                {
                    "sector_code": "G45",
                    "sector_name": "IT",
                    "industry_group_code": "G4530",
                    "industry_group_name": "반도체와반도체장비",
                    "industry_code": "278",
                    "industry_name": "반도체와반도체장비",
                    "stock_count": 173,
                    "total_marcap": 2_035_000_000_000_000,
                    "total_amount": 4_756_000_000_000,
                    "weighted_changes_ratio": 2.45,
                    "avg_changes_ratio": 1.12,
                    "avg_rs": 74.2,
                    "rs_80_plus_count": 37,
                    "new_high_52w_count": 4,
                    "advancing_count": 110,
                    "unchanged_count": 8,
                    "declining_count": 55,
                    "top_stocks": "삼성전자|005930|2.5|1000,SK하이닉스|000660|3.1|500",
                }
            ]
        },
    )

    res_latest = client.get("/partials/sectors/overview")
    assert res_latest.status_code == 200
    assert res_latest.headers["cache-control"] == LATEST_PARTIAL_CACHE_HEADERS["Cache-Control"]
    _assert_partial_purity(res_latest.text)
    assert "반도체와반도체장비" in res_latest.text
    assert 'aria-label="카드 보기"' in res_latest.text
    assert 'aria-label="히트맵 보기"' in res_latest.text
    assert 'aria-label="분류 단계"' not in res_latest.text
    assert 'aria-label="상위 분류로 이동"' in res_latest.text
    assert "headerTitle" in res_latest.text
    assert "headerCount" in res_latest.text
    assert "headerReturn" in res_latest.text
    assert "평균 RS" not in res_latest.text
    assert 'id="sector-canvas-loading"' in res_latest.text
    assert 'hx-indicator="#sector-canvas-loading"' in res_latest.text
    assert "소속 종목을 불러오는 중" not in res_latest.text

    res_dated = client.get("/partials/sectors/overview?date=2026-12-30&market=KOSPI")
    assert res_dated.status_code == 200
    assert res_dated.headers["cache-control"] == DATED_PARTIAL_CACHE_HEADERS["Cache-Control"]

    monkeypatch.setattr(tinybird.sector_overview, "query", lambda params: {"data": []})
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {"data": [{"date": "2026-12-30"}]},
    )
    res_empty = client.get("/partials/sectors/overview?date=2026-02-01")
    assert res_empty.status_code == 200
    assert res_empty.headers["cache-control"] == NO_STORE_HEADERS["Cache-Control"]
    assert 'data-no-data-date-state="true"' in res_empty.text


def test_sector_stocks_partial_returns_pure_fragment(client, monkeypatch):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-12-30"}]},
    )
    monkeypatch.setattr(
        tinybird.sector_stocks,
        "query",
        lambda params: {
            "data": [
                {
                    "name": "삼성전자",
                    "code": "005930",
                    "market": "KOSPI",
                    "sector_code": "G45",
                    "sector_name": "IT",
                    "industry_group_code": "G4530",
                    "industry_group_name": "반도체와반도체장비",
                    "industry_code": "278",
                    "industry_name": "반도체와반도체장비",
                    "wgt": 51.66,
                    "close": 176400,
                    "volume": 10991537,
                    "changes": -4700,
                    "changes_ratio": -2.6,
                    "marcap": 1_029_529_662_868_800,
                    "amount": 1_934_725_700_850,
                    "rs": 24.0,
                    "rs_1m": 12.0,
                    "rs_3m": 7.0,
                    "rs_6m": 5.0,
                    "rs_12m": 93.0,
                    "prev_high_52w": 374500,
                    "prev_high_all_time": 374500,
                }
            ]
        },
    )

    res = client.get("/partials/sectors/stocks?date=2026-12-30&industry_group_code=G4530")

    assert res.status_code == 200
    assert res.headers["cache-control"] == DATED_PARTIAL_CACHE_HEADERS["Cache-Control"]
    _assert_partial_purity(res.text)
    assert "005930" in res.text
    assert "sectorStocksTreemap" in res.text
    assert "visibleStockCards" in res.text
    assert "<table" not in res.text.lower()
