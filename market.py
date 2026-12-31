INDEX_SOURCE_SYMBOLS = {
  "KOSPI": ("KS11", "YAHOO:^KS11", "NAVER:KOSPI"),
  "KOSDAQ": ("KQ11", "YAHOO:^KQ11", "NAVER:KOSDAQ"),
}


def fetch_market_index(market_name, start=None, end=None, min_rows=15):
  """시장 지수(KOSPI/KOSDAQ) 일봉 OHLCV를 다중 소스 폴백으로 조회합니다.

  1. KRX 직접 조회 (KS11/KQ11, 로그인 불필요, 전체 기간 지원)
  2. Yahoo Finance 폴백 (YAHOO:^KS11/YAHOO:^KQ11)
  3. Naver 폴백 (NAVER:KOSPI/NAVER:KOSDAQ)
  """
  import FinanceDataReader as fdr
  import pandas as pd

  key = market_name.upper()
  symbols = INDEX_SOURCE_SYMBOLS.get(key, (market_name,))
  errors = []

  for symbol in symbols:
    try:
      kwargs = {}
      if start is not None:
        kwargs["start"] = start
      if end is not None:
        kwargs["end"] = end
      df = fdr.DataReader(symbol, **kwargs)
      if df is None or df.empty:
        reason = "empty DataFrame"
        print(f"⚠️ {market_name} 지수 조회 실패 ({symbol}: {reason}), 다음 소스로 폴백합니다.")
        errors.append(f"{symbol}: {reason}")
        continue

      cleaned = df.dropna(subset=["High", "Low", "Close"]).copy()
      if len(cleaned) < min_rows:
        reason = f"insufficient rows ({len(cleaned)} < {min_rows})"
        print(f"⚠️ {market_name} 지수 조회 실패 ({symbol}: {reason}), 다음 소스로 폴백합니다.")
        errors.append(f"{symbol}: {reason}")
        continue

      if getattr(cleaned.index, "tz", None) is not None:
        cleaned.index = cleaned.index.tz_localize(None)
      cleaned.index = pd.to_datetime(cleaned.index).normalize()
      print(f"✅ {market_name} 지수 조회 완료 ({symbol}, {len(cleaned)}행)")
      return cleaned
    except Exception as e:
      print(f"⚠️ {market_name} 지수 조회 오류 ({symbol}: {e}), 다음 소스로 폴백합니다.")
      errors.append(f"{symbol}: {e}")

  raise RuntimeError(
      f"시장 지수({market_name}) 데이터 조회에 실패했습니다: {'; '.join(errors)}"
  )


def add_indicators(df):
  """시장 지수 DataFrame에 보조 지표 열을 추가하여 반환"""
  import pandas_ta as ta
  df['RSI'] = ta.rsi(df['Close'], length=14)
  adx_data = ta.adx(high=df['High'], low=df['Low'], close=df['Close'], length=14, mamode='EMA')
  df['ADX'] = adx_data['ADX_14']
  df['DI'] = adx_data['DMP_14'] > adx_data['DMN_14']
  df['MA5'] = df['Close'].rolling(window=5).mean()
  df['MA20'] = df['Close'].rolling(window=20).mean()
  df['MA60'] = df['Close'].rolling(window=60).mean()
  df['MA120'] = df['Close'].rolling(window=120).mean()
  return df

def get_signal(ma20_up, adx, di, ma5_up):
  """공통 시장 상태 평가 로직 (green, yellow, red)"""
  if ma20_up and 20 <= adx and di:
    if 25 <= adx and ma5_up:
      return "green"
    elif 20 <= adx < 25 or not ma5_up:
      return "yellow"
  return "red"