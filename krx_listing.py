import os

import FinanceDataReader as fdr
import pandas as pd

import krx_auth

_MARCAP_MARKETS = {"KRX", "KOSPI", "KOSDAQ", "KONEX", "KRX-MARCAP"}
_DESC_MARKETS = {"KRX-DESC", "KOSPI-DESC", "KOSDAQ-DESC", "KONEX-DESC"}

_krx_logged_in = False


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


def _ensure_krx_login() -> bool:
  """최초 1회만 KRX 로그인을 수행합니다. 자격 증명 미설정/실패 시 False를 반환합니다."""
  global _krx_logged_in
  if _krx_logged_in:
    return True

  krx_id = os.getenv("KRX_ID")
  krx_pw = os.getenv("KRX_PW")
  if not krx_id or not krx_pw:
    print("⚠️ KRX_ID/KRX_PW 환경 변수가 설정되지 않아 fdr.StockListing 캐시로 폴백합니다.")
    return False

  try:
    print("🔐 KRX 정보데이터시스템 로그인 진행 중...")
    if not krx_auth.login_krx(krx_id, krx_pw):
      print("⚠️ KRX 로그인에 실패했습니다. fdr.StockListing 캐시로 폴백합니다.")
      return False
  except Exception as e:
    print(f"⚠️ KRX 로그인 중 오류 발생 ({e}), fdr.StockListing 캐시로 폴백합니다.")
    return False

  _krx_logged_in = True
  print("✅ KRX 로그인 성공! 세션 쿠키가 확보되었습니다.")
  return True


def fetch_krx_listing(market: str):
  """KRX 종목 리스트를 KRX 직접 조회 우선으로 가져오고, 실패 시 캐시로 폴백합니다.

  1. KRX_ID/KRX_PW가 설정된 경우 최초 1회 로그인 후 KrxMarcapListing / KrxStockListing으로
     KRX 실시간 데이터를 직접 조회합니다. (fdr_krx_data_cache의 404 및 장전 빈 스냅샷 방지)
  2. 직접 조회가 불가능하거나 실패하면 fdr.StockListing(market) 캐시로 폴백하되,
     Marcap/Close 유효성 검증을 통과한 데이터만 반환합니다.
  """
  market_upper = market.upper()
  is_marcap = market_upper in _MARCAP_MARKETS
  is_desc = market_upper in _DESC_MARKETS

  if (is_marcap or is_desc) and _ensure_krx_login():
    try:
      from FinanceDataReader.krx.listing import KrxMarcapListing, KrxStockListing

      if is_marcap:
        df = KrxMarcapListing(market_upper).read()
        df = _normalize_listing_columns(df)
        df = _apply_fdr_workarounds(df)
        _validate_marcap_listing(df, market_upper)
        return df

      df = KrxStockListing(market_upper).read()
      if df is None or df.empty:
        raise ValueError(f"{market_upper} 종목 설명 리스트가 비어 있습니다.")
      return df
    except Exception as direct_err:
      print(
          f"⚠️ KRX 직접 조회 실패 ({market_upper}: {direct_err}), "
          "fdr.StockListing 캐시로 폴백합니다."
      )

  df = fdr.StockListing(market_upper)
  df = _normalize_listing_columns(df)
  if is_marcap:
    df = _apply_fdr_workarounds(df)
    _validate_marcap_listing(df, market_upper)
  return df
