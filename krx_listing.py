import os

import FinanceDataReader as fdr

import krx_auth

_MARCAP_MARKETS = {"KRX", "KOSPI", "KOSDAQ", "KONEX", "KRX-MARCAP"}
_DESC_MARKETS = {"KRX-DESC", "KOSPI-DESC", "KOSDAQ-DESC", "KONEX-DESC"}

_krx_logged_in = False


def _normalize_listing_columns(df):
  """구버전 FDR의 오타 컬럼명(ChagesRatio)을 ChangesRatio로 정규화합니다."""
  if "ChangesRatio" not in df.columns and "ChagesRatio" in df.columns:
    df = df.rename(columns={"ChagesRatio": "ChangesRatio"})
  return df


def _ensure_krx_login() -> None:
  """지연 로그인: 캐시 조회 실패 시 최초 1회만 KRX 로그인을 수행합니다."""
  global _krx_logged_in
  if _krx_logged_in:
    return

  krx_id = os.getenv("KRX_ID")
  krx_pw = os.getenv("KRX_PW")
  if not krx_id or not krx_pw:
    raise RuntimeError(
        "KRX_ID/KRX_PW 환경 변수가 설정되지 않아 KRX 직접 조회로 폴백할 수 없습니다."
    )

  print("🔐 KRX 정보데이터시스템 지연 로그인 진행 중...")
  if not krx_auth.login_krx(krx_id, krx_pw):
    raise RuntimeError("KRX 로그인에 실패했습니다. 아이디와 비밀번호를 확인하세요.")

  _krx_logged_in = True
  print("✅ KRX 로그인 성공! 세션 쿠키가 확보되었습니다.")


def fetch_krx_listing(market: str):
  """KRX 종목 리스트를 캐시 우선으로 조회하고, 실패 시 KRX 직접 조회로 폴백합니다.

  1. 기본 경로인 fdr.StockListing(market) (fdr_krx_data_cache)을 먼저 조회합니다.
  2. 캐시 미반영(HTTP 404) 등으로 실패하면 지연 로그인 후
     KrxMarcapListing / KrxStockListing으로 KRX에서 직접 조회합니다.
  """
  market_upper = market.upper()

  try:
    df = fdr.StockListing(market_upper)
    return _normalize_listing_columns(df)
  except Exception as cache_err:
    if market_upper not in _MARCAP_MARKETS and market_upper not in _DESC_MARKETS:
      raise

    print(
        f"⚠️ fdr.StockListing('{market_upper}') 캐시 조회 실패 ({cache_err}), "
        "KRX 직접 조회로 폴백합니다."
    )
    _ensure_krx_login()

    from FinanceDataReader.krx.listing import KrxMarcapListing, KrxStockListing

    if market_upper in _MARCAP_MARKETS:
      df = KrxMarcapListing(market_upper).read()
      return _normalize_listing_columns(df)

    return KrxStockListing(market_upper).read()
