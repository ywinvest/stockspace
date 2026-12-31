import numpy as np
import pandas as pd
import pytest

import woo2


def _make_runner_df(rows: list[dict], start: str = "2026-01-05") -> pd.DataFrame:
    """Build a synthetic runner_data DataFrame starting on sell_date (iloc 0)."""
    dates = pd.bdate_range(start=start, periods=len(rows))
    defaults = {
        "Open": 150.0,
        "High": 155.0,
        "Low": 145.0,
        "Close": 150.0,
        "Volume": 1_000.0,
        "Change": 0.0,
        "MA20": 130.0,
        "MA20_Slope": 0.01,
        "Highest_22": 155.0,
        "ATR_22": 5.0,
    }
    records = [{**defaults, **row} for row in rows]
    return pd.DataFrame(records, index=dates)


def _spike_row(
    open_price: float = 150.0,
    high_price: float = 155.0,
    close_price: float = 135.0,
    volume: float = 2_000.0,
) -> dict:
    """Create a candle satisfying volume_spike_drop (Close/Open - 1 = -10% < -8%, Change = -10% < -8%)."""
    return {
        "Open": open_price,
        "High": high_price,
        "Low": close_price,
        "Close": close_price,
        "Volume": volume,
        "Change": -0.10,
    }


@pytest.mark.parametrize(
    ("t1_row", "t2_row", "expected_exit_iloc"),
    [
        pytest.param(
            # T+1 bullish & Close > High[T]=155 -> immediate reset; T+2 bearish pullback does NOT exit
            {"Open": 140.0, "Close": 156.0, "Volume": 800.0},
            {"Open": 160.0, "Close": 152.0, "Volume": 500.0},
            None,
            id="t1-bullish-breaks-high-resets-even-if-t2-bearish",
        ),
        pytest.param(
            # T+1 bearish -> early exit at T+1 (iloc 2) without waiting for T+2
            {"Open": 138.0, "Close": 134.0, "Volume": 1_500.0},
            {"Open": 135.0, "Close": 160.0, "Volume": 2_000.0},
            2,
            id="t1-bearish-early-exits-at-t1",
        ),
        pytest.param(
            # T+1 doji (Close == Open) -> not bullish -> early exit at T+1 (iloc 2)
            {"Open": 136.0, "Close": 136.0, "Volume": 1_500.0},
            {"Open": 136.0, "Close": 160.0, "Volume": 2_000.0},
            2,
            id="t1-doji-early-exits-at-t1",
        ),
        pytest.param(
            # T+1 gapped above High[T] but closed bearish -> not bullish -> early exit at T+1
            {"Open": 162.0, "Close": 158.0, "Volume": 2_500.0},
            {"Open": 158.0, "Close": 165.0, "Volume": 1_500.0},
            2,
            id="t1-gap-up-bearish-early-exits-at-t1",
        ),
        pytest.param(
            # T+1 bullish <= High[T], T+2 bullish > High[T] & Vol[T+1]+Vol[T+2]=2100 > Vol[T]=2000 -> holds
            {"Open": 136.0, "Close": 148.0, "Volume": 1_100.0},
            {"Open": 148.0, "Close": 156.0, "Volume": 1_000.0},
            None,
            id="t2-cumulative-recovery-bullish-high-and-volume-holds",
        ),
        pytest.param(
            # T+1 bullish <= High[T], T+2 bullish > Open[T]=150 but <= High[T]=155 -> exits at T+2 (iloc 3)
            {"Open": 136.0, "Close": 148.0, "Volume": 1_200.0},
            {"Open": 148.0, "Close": 155.0, "Volume": 1_200.0},
            3,
            id="t2-close-equal-to-spike-high-exits-at-t2",
        ),
        pytest.param(
            # T+1 bullish, T+2 bullish > High[T], but Vol[T+1]+Vol[T+2] == 2000 <= Vol[T]=2000 -> exits at T+2
            {"Open": 136.0, "Close": 148.0, "Volume": 1_000.0},
            {"Open": 148.0, "Close": 156.0, "Volume": 1_000.0},
            3,
            id="t2-volume-sum-equal-to-spike-volume-exits-at-t2",
        ),
        pytest.param(
            # T+1 bullish, T+2 > High[T] & volume sufficient, but T+2 is bearish -> exits at T+2
            {"Open": 136.0, "Close": 148.0, "Volume": 1_200.0},
            {"Open": 160.0, "Close": 156.0, "Volume": 1_200.0},
            3,
            id="t2-bearish-despite-above-high-exits-at-t2",
        ),
        pytest.param(
            # T+1 exact equal to High[T]=155 (not > High[T]) extends to T+2; T+2 fails -> exits at T+2
            {"Open": 140.0, "Close": 155.0, "Volume": 1_200.0},
            {"Open": 154.0, "Close": 153.0, "Volume": 1_200.0},
            3,
            id="t1-equal-to-high-extends-and-t2-fails",
        ),
    ],
)
def test_calculate_volume_spike_drop_confirmed_plan_a(t1_row, t2_row, expected_exit_iloc):
    rows = [
        {"Open": 148.0, "Close": 150.0, "Volume": 1_000.0},  # iloc 0: sell_date
        _spike_row(open_price=150.0, high_price=155.0, close_price=135.0, volume=2_000.0),  # iloc 1: T
        t1_row,  # iloc 2: T+1
        t2_row,  # iloc 3: T+2
        {"Open": 155.0, "Close": 157.0, "Volume": 1_000.0},  # iloc 4: T+3
    ]
    runner_df = _make_runner_df(rows)
    valid_dates_mask = runner_df.index > runner_df.index[0]

    confirmed = woo2.calculate_volume_spike_drop_confirmed(runner_df, valid_dates_mask)
    first_exit = woo2._first_signal_date(confirmed)

    expected_date = runner_df.index[expected_exit_iloc] if expected_exit_iloc is not None else None
    assert first_exit == expected_date


def test_t1_immediate_recovery_resets_and_allows_fresh_spike_at_t2():
    rows = [
        {"Open": 148.0, "Close": 150.0, "Volume": 1_000.0},  # iloc 0: sell_date
        _spike_row(open_price=150.0, high_price=155.0, close_price=135.0, volume=2_000.0),  # iloc 1: T1
        {"Open": 140.0, "High": 158.0, "Close": 156.0, "Volume": 1_500.0},  # iloc 2: T1+1 recovers (>155), resets!
        _spike_row(open_price=156.0, high_price=160.0, close_price=140.0, volume=3_000.0),  # iloc 3: T2 fresh spike
        {"Open": 141.0, "High": 142.0, "Close": 138.0, "Volume": 1_000.0},  # iloc 4: T2+1 bearish -> exit
    ]
    runner_df = _make_runner_df(rows)
    valid_dates_mask = runner_df.index > runner_df.index[0]

    confirmed = woo2.calculate_volume_spike_drop_confirmed(runner_df, valid_dates_mask)

    assert woo2._first_signal_date(confirmed) == runner_df.index[4]


def test_spike_on_sell_date_is_ignored():
    rows = [
        _spike_row(open_price=150.0, high_price=155.0, close_price=135.0, volume=2_000.0),  # iloc 0: sell_date
        {"Open": 136.0, "Close": 134.0, "Volume": 1_000.0},
        {"Open": 134.0, "Close": 132.0, "Volume": 1_000.0},
        {"Open": 132.0, "Close": 131.0, "Volume": 1_000.0},
    ]
    runner_df = _make_runner_df(rows)
    valid_dates_mask = runner_df.index > runner_df.index[0]

    confirmed = woo2.calculate_volume_spike_drop_confirmed(runner_df, valid_dates_mask)

    assert not confirmed.any()


@pytest.mark.parametrize(
    "rows",
    [
        pytest.param(
            [
                {"Open": 148.0, "Close": 150.0, "Volume": 1_000.0},
                _spike_row(),
            ],
            id="spike-on-last-bar-len-2",
        ),
        pytest.param(
            [
                {"Open": 148.0, "Close": 150.0, "Volume": 1_000.0},
                _spike_row(),
                {"Open": 136.0, "Close": 145.0, "Volume": 1_000.0},  # bullish T+1 awaiting T+2
            ],
            id="bullish-t1-on-last-bar-len-3",
        ),
    ],
)
def test_insufficient_bars_after_spike_does_not_confirm_prematurely(rows):
    runner_df = _make_runner_df(rows)
    valid_dates_mask = runner_df.index > runner_df.index[0]

    confirmed = woo2.calculate_volume_spike_drop_confirmed(runner_df, valid_dates_mask)

    assert not confirmed.any()


@pytest.mark.parametrize(
    ("nan_iloc", "nan_col"),
    [
        pytest.param(1, "High", id="nan-spike-high"),
        pytest.param(2, "Close", id="nan-t1-close"),
        pytest.param(2, "Volume", id="nan-t1-volume"),
        pytest.param(3, "Close", id="nan-t2-close"),
        pytest.param(3, "Volume", id="nan-t2-volume"),
    ],
)
def test_nan_values_do_not_trigger_false_positive_exit(nan_iloc, nan_col):
    rows = [
        {"Open": 148.0, "Close": 150.0, "Volume": 1_000.0},
        _spike_row(open_price=150.0, high_price=155.0, close_price=135.0, volume=2_000.0),
        {"Open": 136.0, "Close": 145.0, "Volume": 1_000.0},
        {"Open": 145.0, "Close": 148.0, "Volume": 1_000.0},
    ]
    rows[nan_iloc][nan_col] = np.nan
    runner_df = _make_runner_df(rows)
    valid_dates_mask = runner_df.index > runner_df.index[0]

    confirmed = woo2.calculate_volume_spike_drop_confirmed(runner_df, valid_dates_mask)

    assert not confirmed.any()


def _make_trade_dataset(post_tp_rows: list[dict]):
    """Build minimal synthetic stock_df + kospi_df + kosdaq_df that triggers a woo2 entry and Stage-1 TP."""
    base_rows = [
        # iloc 0: prior day (prevents NaN on Volume.shift(1))
        {
            "Open": 95.0,
            "High": 98.0,
            "Low": 94.0,
            "Close": 97.0,
            "Volume": 1_000.0,
            "Change": 0.01,
            "First_52WeekHigh_Break": False,
        },
        # iloc 1: buy_date (Close = 100.0 -> TP = 124.2, SL = 92.0, strong trailing = 108.2)
        {
            "Open": 98.0,
            "High": 101.0,
            "Low": 97.0,
            "Close": 100.0,
            "Volume": 1_500.0,
            "Change": 0.03,
            "First_52WeekHigh_Break": True,
        },
        # iloc 2: sell_date (Stage-1 half TP via High >= 124.2, Open < 124.2)
        {
            "Open": 120.0,
            "High": 130.0,
            "Low": 119.0,
            "Close": 128.0,
            "Volume": 1_200.0,
            "Change": 0.28,
            "First_52WeekHigh_Break": False,
        },
    ]
    all_rows = base_rows + post_tp_rows
    dates = pd.bdate_range(start="2026-01-05", periods=len(all_rows))
    defaults = {
        "Open": 130.0,
        "High": 135.0,
        "Low": 125.0,
        "Close": 130.0,
        "Volume": 1_000.0,
        "Change": 0.0,
        "Pre52WeekHigh": 99.0,
        "First_52WeekHigh_Break": False,
        "MA20": 110.0,
        "MA20_Slope": 0.01,
        "MA60_Slope": 0.01,
        "MA120_Slope": 0.01,
        "MA240_Slope": 0.01,
        "MA20_Gap": 0.10,
        "Highest_22": 140.0,
        "ATR_22": 10.0,
        "Code": "005930",
        "Name": "테스트종목",
        "Marcap": 500_000_000_000,
        "Market": "KOSPI",
    }
    stock_df = pd.DataFrame([{**defaults, **r} for r in all_rows], index=dates)

    index_df = pd.DataFrame(
        {
            "RSI": 55.0,
            "MA5_Up": True,
            "MA20_Up": True,
            "MA60_Up": True,
            "MA120_Up": True,
            "ADX": 30.0,
            "DI": True,
        },
        index=dates,
    )
    return stock_df, index_df, index_df.copy()


def test_buy_and_sell_exits_at_t1_when_t1_is_bearish():
    post_tp = [
        _spike_row(open_price=140.0, high_price=145.0, close_price=125.0, volume=2_500.0),  # iloc 3: T
        {"Open": 126.0, "Close": 124.0, "Volume": 1_200.0},  # iloc 4: T+1 bearish -> early exit
        {"Open": 124.0, "Close": 150.0, "Volume": 2_000.0},  # iloc 5: T+2
    ]
    stock_df, kospi_df, kosdaq_df = _make_trade_dataset(post_tp)

    trades = woo2.buy_and_sell(stock_df, kospi_df, kosdaq_df)

    assert len(trades) == 1
    trade = trades.iloc[0]
    assert trade["Full_Sell_Date"] == stock_df.index[4]
    assert trade["Full_Sell_Price"] == pytest.approx(124.0)
    assert trade["Full_Sell_Reason"] == "volume spike drop"


def test_buy_and_sell_exits_at_t2_when_volume_sum_insufficient():
    post_tp = [
        _spike_row(open_price=140.0, high_price=145.0, close_price=125.0, volume=2_500.0),  # iloc 3: T
        {"Open": 126.0, "Close": 136.0, "Volume": 1_000.0},  # iloc 4: T+1 bullish <= 145
        {"Open": 136.0, "Close": 148.0, "Volume": 1_200.0},  # iloc 5: T+2 > 145, but vol sum 2200 <= 2500 -> sell
    ]
    stock_df, kospi_df, kosdaq_df = _make_trade_dataset(post_tp)

    trades = woo2.buy_and_sell(stock_df, kospi_df, kosdaq_df)

    assert len(trades) == 1
    trade = trades.iloc[0]
    assert trade["Full_Sell_Date"] == stock_df.index[5]
    assert trade["Full_Sell_Price"] == pytest.approx(148.0)
    assert trade["Full_Sell_Reason"] == "volume spike drop"


def test_buy_and_sell_holds_on_t2_cumulative_recovery():
    post_tp = [
        _spike_row(open_price=140.0, high_price=145.0, close_price=125.0, volume=2_500.0),  # iloc 3: T
        {"Open": 126.0, "Close": 136.0, "Volume": 1_400.0},  # iloc 4: T+1 bullish <= 145
        {"Open": 136.0, "Close": 148.0, "Volume": 1_300.0},  # iloc 5: T+2 bullish > 145 & vol 2700 > 2500 -> hold!
        {"Open": 148.0, "Close": 152.0, "Volume": 1_000.0},  # iloc 6: T+3
    ]
    stock_df, kospi_df, kosdaq_df = _make_trade_dataset(post_tp)

    trades = woo2.buy_and_sell(stock_df, kospi_df, kosdaq_df)

    assert len(trades) == 1
    trade = trades.iloc[0]
    assert pd.isna(trade["Full_Sell_Date"])
    assert trade["Full_Sell_Reason"] is None


def test_buy_and_sell_trailing_stop_during_grace_window_exits_immediately():
    post_tp = [
        _spike_row(open_price=140.0, high_price=145.0, close_price=125.0, volume=2_500.0),  # iloc 3: T
        {"Open": 100.0, "Close": 105.0, "Volume": 1_000.0},  # iloc 4: T+1 bullish, but Close < trailing stop 108.2
        {"Open": 105.0, "Close": 150.0, "Volume": 2_000.0},  # iloc 5: T+2
    ]
    stock_df, kospi_df, kosdaq_df = _make_trade_dataset(post_tp)

    trades = woo2.buy_and_sell(stock_df, kospi_df, kosdaq_df)

    assert len(trades) == 1
    trade = trades.iloc[0]
    assert trade["Full_Sell_Date"] == stock_df.index[4]
    assert trade["Full_Sell_Price"] == pytest.approx(105.0)
    assert trade["Full_Sell_Reason"] == "trailing stop"


def test_live_daily_find_sell_candidates_has_no_lookahead_bias():
    post_tp = [
        _spike_row(open_price=140.0, high_price=145.0, close_price=125.0, volume=2_500.0),  # iloc 3: T
        {"Open": 126.0, "Close": 135.0, "Volume": 1_000.0},  # iloc 4: T+1 bullish <= 145
        {"Open": 135.0, "Close": 142.0, "Volume": 1_000.0},  # iloc 5: T+2 <= 145 -> confirmed today
    ]
    full_stock, full_kospi, full_kosdaq = _make_trade_dataset(post_tp)

    # Day T: spike occurs, no sell candidate yet
    t_trades = woo2.buy_and_sell(full_stock.iloc[:4].copy(), full_kospi.iloc[:4], full_kosdaq.iloc[:4])
    assert woo2.find_sell_candidates(t_trades, full_stock.index[3].date()).empty

    # Day T+1: bullish recovery in progress, no sell candidate yet
    t1_trades = woo2.buy_and_sell(full_stock.iloc[:5].copy(), full_kospi.iloc[:5], full_kosdaq.iloc[:5])
    assert woo2.find_sell_candidates(t1_trades, full_stock.index[4].date()).empty

    # Day T+2: confirmed today -> Slack sell candidate emitted today
    t2_trades = woo2.buy_and_sell(full_stock.copy(), full_kospi, full_kosdaq)
    candidates = woo2.find_sell_candidates(t2_trades, full_stock.index[5].date())
    assert len(candidates) == 1
    assert candidates.iloc[0]["Full_Sell_Reason"] == "volume spike drop"
