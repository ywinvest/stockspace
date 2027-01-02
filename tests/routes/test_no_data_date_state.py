import pytest

from tinybird.client import tinybird


@pytest.mark.parametrize(
    "url",
    [
        "/partials/markets/status?date=2026-02-01",
        "/partials/markets/ranking?date=2026-02-01",
        "/partials/stocks/rs?date=2026-02-01",
        "/partials/stocks/new-highs?date=2026-02-01",
        "/partials/stocks/screener?date=2026-02-01",
        "/partials/sectors/overview?date=2026-02-01",
    ],
)
def test_all_five_partials_render_unified_no_data_date_state(client, monkeypatch, url):
    monkeypatch.setattr(
        tinybird.latest_rs_date,
        "query",
        lambda *args, **kwargs: {"data": [{"date": "2026-01-30"}]},
    )
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {
            "data": [
                {
                    "date": "2026-01-30",
                    "close": 2500.0,
                    "change": 0.01,
                    "ma5": 2490.0,
                    "ma20": 2450.0,
                    "adx": 25.0,
                    "di": 1,
                }
            ]
        },
    )
    monkeypatch.setattr(tinybird.market_ranking_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.rs_leader_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.new_high_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.new_high_breadth_history, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.screen_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(tinybird.sector_overview, "query", lambda params: {"data": []})

    response = client.get(url, headers={"HX-Request": "true"})

    assert response.status_code == 200
    assert 'data-no-data-date-state="true"' in response.text
    assert "2026-02-01 데이터가 없습니다" in response.text
    assert "휴장일이거나 아직 시세 데이터가 반영되지 않았습니다." in response.text
    assert 'data-select-date="2026-01-30"' in response.text
    assert "최근 데이터 보기" in response.text
    assert "필터 초기화" not in response.text


def test_screener_valid_trading_day_zero_matches_keeps_filter_reset_state(client, monkeypatch):
    monkeypatch.setattr(tinybird.screen_stocks, "query", lambda params: {"data": []})
    monkeypatch.setattr(
        tinybird.latest_market_indices,
        "query",
        lambda params: {"data": [{"date": "2026-01-30"}]},
    )

    response = client.get(
        "/partials/stocks/screener?date=2026-01-30&min_rs=99",
        headers={"HX-Request": "true"},
    )

    assert response.status_code == 200
    assert 'data-no-data-date-state="true"' not in response.text
    assert "선택한 조건에 해당하는 종목이 없습니다." in response.text
    assert "필터 초기화" in response.text
