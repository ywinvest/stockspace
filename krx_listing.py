import FinanceDataReader as fdr
import pandas as pd

_MARCAP_MARKETS = {"KRX", "KOSPI", "KOSDAQ", "KONEX", "KRX-MARCAP"}
_DESC_MARKETS = {"KRX-DESC", "KOSPI-DESC", "KOSDAQ-DESC", "KONEX-DESC"}
_MKT_ID_MAP = {"KRX-MARCAP": "ALL", "KRX": "ALL", "KOSPI": "STK", "KOSDAQ": "KSQ", "KONEX": "KNX"}


def _normalize_listing_columns(df):
  """구버전 FDR의 오타 컬럼명(ChagesRatio)을 ChangesRatio로 정규화합니다."""
  if "ChangesRatio" not in df.columns and "ChagesRatio" in df.columns:
    df = df.rename(columns={"ChagesRatio": "ChangesRatio"})
  return df


def _apply_fdr_workarounds(df):
  """FinanceDataReader 업스트림 버그 우회.

  WORKAROUND(FinanceDataReader): KrxMarcapListing.read()의 numeric_cols에서
  TDD_CLSPRC(Close)가 누락되어 문자열(object)로 반환되는 버그를 우회합니다.
  업스트림 PR 반영 및 릴리즈 후 이 함수 호출을 제거할 수 있습니다.
  """
  if "Close" in df.columns and not pd.api.types.is_numeric_dtype(df["Close"]):
    df["Close"] = pd.to_numeric(df["Close"].replace(",", "", regex=True), errors="coerce")
  return df


def _validate_marcap_listing(df, market: str) -> None:
  """장전 빈 스냅샷(Marcap/Close가 모두 NaN 또는 비숫자) 여부를 검증합니다."""
  if df is None or df.empty:
    raise ValueError(f"{market} 종목 리스트가 비어 있습니다.")

  if "Marcap" not in df.columns or "Close" not in df.columns:
    raise ValueError(f"{market} 종목 리스트에 필수 컬럼(Marcap/Close)이 누락되었습니다.")

  valid_marcap = (pd.to_numeric(df["Marcap"], errors="coerce") > 0).sum()
  valid_close = (pd.to_numeric(df["Close"], errors="coerce") > 0).sum()
  if valid_marcap == 0 or valid_close == 0:
    raise ValueError(
        f"{market} 종목 리스트의 시세/시가총액 데이터가 비어 있습니다 "
        f"(valid_marcap={valid_marcap}, valid_close={valid_close})."
    )


def _fetch_krx_marcap_by_date(market_upper: str, date_str: str) -> pd.DataFrame:
  """KRX [12001] 전종목 시세(MDCSTAT01501)를 특정 거래일(YYYY-MM-DD / YYYYMMDD)로 직접 조회합니다."""
  from FinanceDataReader.krx.listing import krx_json

  trd_dd = date_str.replace("-", "").strip()
  data = {
      "bld": "dbms/MDC/STAT/standard/MDCSTAT01501",
      "mktId": _MKT_ID_MAP[market_upper],
      "trdDd": trd_dd,
      "share": "1",
      "money": "1",
      "csvxls_isNo": "false",
  }
  rows = krx_json(data).get("OutBlock_1") or []
  if not rows:
    raise ValueError(f"KRX returned no stocks for {trd_dd}")

  df = pd.DataFrame(rows)
  numeric_cols = [
      "TDD_CLSPRC",
      "CMPPREVDD_PRC",
      "FLUC_RT",
      "TDD_OPNPRC",
      "TDD_HGPRC",
      "TDD_LWPRC",
      "ACC_TRDVOL",
      "ACC_TRDVAL",
      "MKTCAP",
      "LIST_SHRS",
  ]
  for col in numeric_cols:
    if col in df.columns:
      df[col] = pd.to_numeric(df[col].astype(str).str.replace(",", "", regex=False), errors="coerce")
  if "SECT_TP_NM" in df.columns:
    df["SECT_TP_NM"] = df["SECT_TP_NM"].mask(df["SECT_TP_NM"] == "")

  df = df.sort_values("MKTCAP", ascending=False)
  cols_map = {
      "ISU_SRT_CD": "Code",
      "ISU_ABBRV": "Name",
      "TDD_CLSPRC": "Close",
      "SECT_TP_NM": "Dept",
      "FLUC_TP_CD": "ChangeCode",
      "CMPPREVDD_PRC": "Changes",
      "FLUC_RT": "ChangesRatio",
      "ACC_TRDVOL": "Volume",
      "ACC_TRDVAL": "Amount",
      "TDD_OPNPRC": "Open",
      "TDD_HGPRC": "High",
      "TDD_LWPRC": "Low",
      "MKTCAP": "Marcap",
      "LIST_SHRS": "Stocks",
      "MKT_NM": "Market",
      "MKT_ID": "MarketId",
  }
  df = df.rename(columns=cols_map).reset_index(drop=True)
  return df


def fetch_krx_listing(market: str, date_str: str | None = None):
  """KRX 종목 리스트를 data.krx.co.kr에서 로그인 및 캐시 폴백 없이 직접 조회합니다.

  - finance-datareader>=0.9.210부터 KRX 로그인 폐지에 맞춰 KrxMarcapListing/KrxStockListing이
    data.krx.co.kr을 직접 호출합니다.
  - date_str(YYYY-MM-DD 또는 YYYYMMDD)이 지정된 시세 조회는 해당 거래일(trdDd) 데이터를 직접 조회합니다.
  """
  market_upper = market.upper()
  is_marcap = market_upper in _MARCAP_MARKETS
  is_desc = market_upper in _DESC_MARKETS

  if is_marcap:
    if date_str:
      df = _fetch_krx_marcap_by_date(market_upper, date_str)
    else:
      from FinanceDataReader.krx.listing import KrxMarcapListing

      df = KrxMarcapListing(market_upper).read()
    df = _normalize_listing_columns(df)
    df = _apply_fdr_workarounds(df)
    _validate_marcap_listing(df, market_upper)
    return df

  if is_desc:
    from FinanceDataReader.krx.listing import KrxStockListing

    df = KrxStockListing(market_upper).read()
    if df is None or df.empty:
      raise ValueError(f"{market_upper} 종목 설명 리스트가 비어 있습니다.")
    return df

  df = fdr.StockListing(market_upper)
  df = _normalize_listing_columns(df)
  return df
