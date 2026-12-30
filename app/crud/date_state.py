from tinybird.client import tinybird


def get_nearest_available_date(target_date: str | None = None) -> str | None:
    """Tinybird에서 target_date 이하의 가장 최근 데이터 적재일(YYYY-MM-DD)을 조회합니다.

    target_date 이전에 데이터가 없는 경우(예: 적재 시작일 이전 날짜) 전체 최신일을 반환합니다.
    """
    try:
        params: dict[str, str | int] = {"market_name": "KOSPI", "limit": 1}
        if target_date:
            params["target_date"] = target_date
        res = tinybird.latest_market_indices.query(params)
        data = res.get("data") or []
        if data and data[0].get("date"):
            return str(data[0]["date"])[:10]
        if target_date:
            latest_res = tinybird.latest_market_indices.query(
                {"market_name": "KOSPI", "limit": 1}
            )
            latest_data = latest_res.get("data") or []
            if latest_data and latest_data[0].get("date"):
                return str(latest_data[0]["date"])[:10]
    except Exception as e:
        print(f"Tinybird query failed for nearest available date ({target_date}): {e}")
    return None


def resolve_missing_date_state(
    target_date: str | None,
    *,
    known_nearest_date: str | None = None,
) -> tuple[bool, str | None]:
    """조회 결과가 비어 있는 target_date가 데이터 미존재일인지 판별하고 이동할 최근 데이터일을 반환합니다.

    Returns:
        (is_no_data_date, fallback_date)
        - is_no_data_date: target_date에 시세 데이터 자체가 없으면 True, 정상 거래일이면 False
        - fallback_date: 이동 가능한 최근 데이터일 (target_date와 다를 때만 제공)
    """
    if not target_date:
        nearest = known_nearest_date or get_nearest_available_date(None)
        return True, nearest

    nearest = (
        known_nearest_date
        if known_nearest_date is not None
        else get_nearest_available_date(target_date)
    )
    if nearest == target_date:
        return False, None
    return True, nearest
