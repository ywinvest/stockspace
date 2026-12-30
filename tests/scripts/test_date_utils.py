import pytest

from scripts.date_utils import parse_date_or_year, parse_target_date


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param("20260628", "2026-06-28", id="yyyymmdd"),
        pytest.param("2026-06-28", "2026-06-28", id="iso-date"),
        pytest.param("  2026-06-28  ", "2026-06-28", id="trimmed"),
    ],
)
def test_parse_target_date(raw, expected):
    assert parse_target_date(raw) == expected


def test_parse_target_date_invalid_raises():
    with pytest.raises(ValueError, match=r"does not match format"):
        parse_target_date("2026/06/28")


@pytest.mark.parametrize(
    ("val", "is_end", "default_year", "expected"),
    [
        pytest.param("2024", False, None, "2024-01-01", id="year-start"),
        pytest.param(2024, True, None, "2024-12-31", id="year-int-end"),
        pytest.param("20240315", False, None, "2024-03-15", id="yyyymmdd"),
        pytest.param("2024-03-15", True, None, "2024-03-15", id="iso"),
        pytest.param(None, False, 2020, "2020-01-01", id="none-default-year"),
        pytest.param("", False, 2021, "2021-01-01", id="empty-default-year"),
    ],
)
def test_parse_date_or_year(val, is_end, default_year, expected):
    assert parse_date_or_year(val, is_end=is_end, default_year=default_year) == expected
