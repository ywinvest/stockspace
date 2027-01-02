import sys
from pathlib import Path
from unittest.mock import MagicMock

import pandas as pd
import pytest

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ingest_daily_krx_sectors as mod


@pytest.mark.parametrize(
    ("raw_name", "expected"),
    [
        ("WICS 반도체와반도체장비", "반도체와반도체장비"),
        ("wics 에너지", "에너지"),
        ("  WICS   전자와 전기제품  ", "전자와 전기제품"),
        ("유틸리티", "유틸리티"),
        ("", ""),
    ],
)
def test_normalize_wics_industry_name(raw_name: str, expected: str):
    assert mod.normalize_wics_industry_name(raw_name) == expected


def test_fetch_and_process_wics_sectors_normalizes_and_deduplicates():
    mock_session = MagicMock()

    def fake_get(url, params, headers, timeout):
        resp = MagicMock()
        resp.raise_for_status.return_value = None
        if params["sec_cd"] == "G4530":
            resp.json.return_value = {
                "list": [
                    {
                        "CMP_CD": "005930",
                        "CMP_KOR": "삼성전자",
                        "SEC_CD": "G45",
                        "SEC_NM_KOR": "IT",
                        "IDX_CD": "G4530",
                        "IDX_NM_KOR": "WICS 반도체와반도체장비",
                        "WGT": 51.66,
                    },
                    {
                        "CMP_CD": "005930",
                        "CMP_KOR": "삼성전자",
                        "SEC_CD": "G45",
                        "SEC_NM_KOR": "IT",
                        "IDX_CD": "G4530",
                        "IDX_NM_KOR": "WICS 반도체와반도체장비",
                        "WGT": 51.66,
                    },
                ]
            }
        else:
            resp.json.return_value = {
                "list": [
                    {
                        "CMP_CD": "005380",
                        "CMP_KOR": "현대차",
                        "SEC_CD": "G25",
                        "SEC_NM_KOR": "경기관련소비재",
                        "IDX_CD": "G2510",
                        "IDX_NM_KOR": "WICS 자동차와부품",
                        "WGT": 34.12,
                    }
                ]
            }
        return resp

    mock_session.get.side_effect = fake_get

    df = mod.fetch_and_process_wics_sectors(
        "2026-12-30",
        session=mock_session,
        industry_codes=("G4530", "G2510"),
        industry_map={
            "005930": ("278", "반도체와반도체장비", "삼성전자"),
            "005935": ("278", "반도체와반도체장비", "삼성전자우"),
            "005380": ("273", "자동차", "현대차"),
            "999999": ("25", "기타", "스팩ETF"),
        },
    )

    assert list(df.columns) == mod.REQUIRED_COLUMNS
    assert len(df) == 3
    assert df.loc[0, "date"] == "2026-12-30"
    assert df.loc[0, "source"] == "wics"
    assert df.loc[0, "code"] == "005930"
    assert df.loc[0, "industry_group_code"] == "G4530"
    assert df.loc[0, "industry_group_name"] == "반도체와반도체장비"
    assert df.loc[0, "industry_code"] == "278"
    assert df.loc[0, "industry_name"] == "반도체와반도체장비"
    assert df.loc[1, "industry_group_code"] == "G2510"
    assert df.loc[1, "industry_code"] == "273"
    assert df.loc[1, "industry_name"] == "자동차"
    # Backfilled preferred stock inherits Level 1/2 parent from industry_code 278 with wgt=0.0
    assert df.loc[2, "code"] == "005935"
    assert df.loc[2, "name"] == "삼성전자우"
    assert df.loc[2, "sector_code"] == "G45"
    assert df.loc[2, "industry_group_code"] == "G4530"
    assert df.loc[2, "industry_code"] == "278"
    assert df.loc[2, "wgt"] == 0.0
    assert "999999" not in set(df["code"])
    assert df["wgt"].dtype == "float32"


def test_fetch_naver_industry_map_parses_groups_and_skips_etc():
    mock_session = MagicMock()

    def fake_get(url, params, headers, timeout):
        resp = MagicMock()
        resp.raise_for_status.return_value = None
        resp.text = "{}"
        if url == mod.NAVER_INDUSTRY_LIST_URL:
            resp.json.return_value = {
                "groups": [
                    {"no": 285, "name": "방송과엔터테인먼트"},
                    {"no": 25, "name": "기타"},
                ]
            }
        else:
            resp.json.return_value = {
                "stocks": [
                    {"itemCode": "352820", "stockName": "하이브"},
                ]
            }
        return resp

    mock_session.get.side_effect = fake_get

    mapping = mod.fetch_naver_industry_map(session=mock_session, max_workers=1)
    assert mapping == {"352820": ("285", "방송과엔터테인먼트", "하이브")}


def test_fetch_and_process_wics_sectors_raises_on_empty_source():
    mock_session = MagicMock()
    resp = MagicMock()
    resp.raise_for_status.return_value = None
    resp.json.return_value = {"list": []}
    mock_session.get.return_value = resp

    with pytest.raises(RuntimeError, match="0 rows"):
        mod.fetch_and_process_wics_sectors(
            "2026-12-30",
            session=mock_session,
            industry_codes=("G4530",),
            include_naver_industry=False,
        )


def test_ingest_daily_sectors_skips_non_trading_day(monkeypatch):
    monkeypatch.setattr(mod, "is_trading_date", lambda d: False)
    fetch_mock = MagicMock()
    monkeypatch.setattr(mod, "fetch_and_process_wics_sectors", fetch_mock)

    mod.ingest_daily_sectors("2027-01-01", dry_run=False)

    fetch_mock.assert_not_called()


def test_ingest_daily_sectors_dry_run_skips_tinybird_writes(monkeypatch):
    sample_df = pd.DataFrame(
        [
            {
                "date": "2026-12-30",
                "code": "005930",
                "name": "삼성전자",
                "source": "wics",
                "sector_code": "G45",
                "sector_name": "IT",
                "industry_group_code": "G4530",
                "industry_group_name": "반도체와반도체장비",
                "industry_code": "278",
                "industry_name": "반도체와반도체장비",
                "wgt": 51.66,
            }
        ]
    )
    monkeypatch.setattr(mod, "is_trading_date", lambda d: True)
    monkeypatch.setattr(mod, "fetch_and_process_wics_sectors", lambda d: sample_df)
    delete_mock = MagicMock()
    upload_mock = MagicMock()
    monkeypatch.setattr(mod, "delete_existing_records", delete_mock)
    monkeypatch.setattr(mod, "upload_parquet_to_tinybird", upload_mock)

    mod.ingest_daily_sectors("2026-12-30", dry_run=True)

    delete_mock.assert_not_called()
    upload_mock.assert_not_called()


def test_ingest_daily_sectors_replaces_existing_wics_idempotently(monkeypatch):
    sample_df = pd.DataFrame(
        [
            {
                "date": "2026-12-30",
                "code": "005930",
                "name": "삼성전자",
                "source": "wics",
                "sector_code": "G45",
                "sector_name": "IT",
                "industry_group_code": "G4530",
                "industry_group_name": "반도체와반도체장비",
                "industry_code": "278",
                "industry_name": "반도체와반도체장비",
                "wgt": 51.66,
            }
        ]
    )
    monkeypatch.setattr(mod, "is_trading_date", lambda d: True)
    monkeypatch.setattr(mod, "fetch_and_process_wics_sectors", lambda d: sample_df)
    monkeypatch.setattr(mod, "check_existing_wics_records", lambda d: 2439)
    monkeypatch.setattr(mod, "tinybird", MagicMock())
    delete_mock = MagicMock()
    upload_mock = MagicMock()
    monkeypatch.setattr(mod, "delete_existing_records", delete_mock)
    monkeypatch.setattr(mod, "upload_parquet_to_tinybird", upload_mock)

    mod.ingest_daily_sectors("2026-12-30", dry_run=False)

    delete_mock.assert_called_once()
    _, ds_name, cond = delete_mock.call_args.args
    assert ds_name == "krx_daily_stock_sectors"
    assert cond == "date = '2026-12-30' AND source = 'wics'"
    upload_mock.assert_called_once()
