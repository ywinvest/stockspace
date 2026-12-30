import numpy as np
import pandas as pd
import pytest

import rs


def test_calculate_indicators_computes_expected_horizon_returns():
    # 253 bars so 252-day shift is valid on the last row
    closes = [100.0] * 252 + [150.0]
    df = pd.DataFrame({"Close": closes})

    result = rs.calculate_indicators(df.copy())

    last = result.iloc[-1]
    assert last["Return_1M"] == pytest.approx(0.5)
    assert last["Return_3M"] == pytest.approx(0.5)
    assert last["Return_6M"] == pytest.approx(0.5)
    assert last["Return_12M"] == pytest.approx(0.5)
    # Earlier rows without enough lookback bars remain NaN
    assert pd.isna(result.iloc[0]["Return_1M"])
    assert pd.isna(result.iloc[251]["Return_12M"])


def test_calculate_indicators_short_history_produces_nan():
    df = pd.DataFrame({"Close": [100.0, 105.0, 110.0]})

    result = rs.calculate_indicators(df.copy())

    for col in ("Return_1M", "Return_3M", "Return_6M", "Return_12M"):
        assert result[col].isna().all()


def test_calculate_relative_strength_ranks_cross_sectionally_and_handles_nan():
    df = pd.DataFrame(
        {
            "Code": ["000001", "000002", "000003", "000004"],
            "Return_1M": [0.1, 0.5, 0.9, np.nan],
            "Return_3M": [0.1, 0.4, 0.8, np.nan],
            "Return_6M": [0.2, 0.5, 0.7, np.nan],
            "Return_12M": [0.3, 0.6, 1.0, np.nan],
        },
        index=["2026-06-28"] * 4,
    )

    result = rs.calculate_relative_strength(df.copy())

    assert "Base_Score" not in result.columns
    # Strongest stock gets top RS (99), weakest non-NaN < middle < top, NaN becomes 0
    rs_by_code = dict(zip(result["Code"], result["RS"]))
    assert rs_by_code["000003"] == 99
    assert rs_by_code["000001"] < rs_by_code["000002"] < rs_by_code["000003"]
    assert rs_by_code["000004"] == 0
    assert (result["RS"] >= 0).all() and (result["RS"] <= 99).all()
