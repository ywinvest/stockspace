import FinanceDataReader as fdr
import pandas as pd
import pytest

import krx_auth
import market


def _sample_ohlcv(rows: int = 20, tz: str | None = None) -> pd.DataFrame:
    dates = pd.bdate_range("2026-01-05", periods=rows, tz=tz)
    return pd.DataFrame(
        {
            "Open": [2500.0 + i for i in range(rows)],
            "High": [2510.0 + i for i in range(rows)],
            "Low": [2490.0 + i for i in range(rows)],
            "Close": [2505.0 + i for i in range(rows)],
            "Volume": [1_000_000] * rows,
        },
        index=dates,
    )


def test_fetch_market_index_uses_primary_krx_source_first(monkeypatch):
    called = []

    def fake_reader(symbol, **kwargs):
        called.append((symbol, kwargs))
        return _sample_ohlcv(25)

    monkeypatch.setattr(fdr, "DataReader", fake_reader)

    df = market.fetch_market_index("KOSPI", start="2014")

    assert called == [("KS11", {"start": "2014"})]
    assert len(df) == 25
    assert df.index.tz is None


@pytest.mark.parametrize(
    "primary_result",
    [
        pytest.param("raise", id="krx-raises-error"),
        pytest.param("empty", id="krx-returns-empty"),
        pytest.param("short", id="krx-returns-insufficient-rows"),
    ],
)
def test_fetch_market_index_falls_back_from_krx_to_naver(monkeypatch, primary_result):
    called = []

    def fake_reader(symbol, **kwargs):
        called.append(symbol)
        if symbol == "KS11":
            if primary_result == "raise":
                raise ValueError("KRX rate limited")
            if primary_result == "empty":
                return pd.DataFrame()
            return _sample_ohlcv(5)  # below min_rows=15
        if symbol == "NAVER:KOSPI":
            return _sample_ohlcv(20)
        return pd.DataFrame()

    monkeypatch.setattr(fdr, "DataReader", fake_reader)

    df = market.fetch_market_index("KOSPI", start="2024-01-01")

    assert called == ["KS11", "NAVER:KOSPI"]
    assert len(df) == 20


def test_fetch_market_index_normalizes_tz_aware_index(monkeypatch):
    def fake_reader(symbol, **kwargs):
        if symbol == "KQ11":
            return pd.DataFrame()
        return _sample_ohlcv(20, tz="Asia/Seoul")

    monkeypatch.setattr(fdr, "DataReader", fake_reader)

    df = market.fetch_market_index("KOSDAQ")

    assert df.index.tz is None
    assert (df.index == df.index.normalize()).all()


def test_fetch_market_index_raises_clear_error_when_all_sources_fail(monkeypatch):
    monkeypatch.setattr(fdr, "DataReader", lambda symbol, **kwargs: pd.DataFrame())

    with pytest.raises(RuntimeError, match=r"시장 지수\(KOSPI\) 데이터 조회에 실패"):
        market.fetch_market_index("KOSPI")


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        pytest.param("https://data.krx.co.kr/comm/bldAttendant/getJsonData.cmd", True, id="krx-subdomain"),
        pytest.param("https://krx.co.kr/path", True, id="krx-root"),
        pytest.param("https://fchart.stock.naver.com/sise.nhn?symbol=KOSPI", False, id="naver"),
        pytest.param("https://query2.finance.yahoo.com/v8/finance/chart/%5EKS11", False, id="yahoo"),
        pytest.param("https://evil-krx.co.kr.example.com/x", False, id="spoofed-host"),
    ],
)
def test_krx_auth_url_scoping(url, expected):
    assert krx_auth._is_krx_url(url) is expected
