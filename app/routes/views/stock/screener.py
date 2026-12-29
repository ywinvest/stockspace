from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.stock import get_latest_rs_date
from app.crud.stock.screener import (
    AMOUNT_OPTIONS,
    FROM_52W_LOW_OPTIONS,
    MA_RISING_OPTIONS,
    MA_TREND_OPTIONS,
    MARCAP_OPTIONS,
    NEW_HIGH_OPTIONS,
    RS_OPTIONS,
    SCREENER_MARKETS,
    SCREENER_PRESETS,
    VOL_RATIO_OPTIONS,
    get_screener_data,
    normalize_screener_params,
)
from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS, select_partial_cache_headers

router = APIRouter(tags=["stock-screener"], include_in_schema=False)


@router.get("/stock/screener", response_class=HTMLResponse)
def stock_screener_page(
    request: Request,
    date: str | None = None,
    q: str | None = None,
    market: str | None = None,
    min_rs: str | None = None,
    rs_accel: str | None = None,
    ma_trend: str | None = None,
    ma_rising: str | None = None,
    new_high: str | None = None,
    from_52w_low: str | None = None,
    vol_ratio: str | None = None,
    marcap: str | None = None,
    min_amount: str | None = None,
    preset: str | None = None,
):
    """종목 스크리너 페이지 셸 서빙"""
    resolved_date = date or get_latest_rs_date()
    filters = normalize_screener_params(
        q=q,
        market=market,
        min_rs=min_rs,
        rs_accel=rs_accel,
        ma_trend=ma_trend,
        ma_rising=ma_rising,
        new_high=new_high,
        from_52w_low=from_52w_low,
        vol_ratio=vol_ratio,
        marcap=marcap,
        min_amount=min_amount,
        preset=preset,
    )
    return templates.TemplateResponse(
        request=request,
        name="pages/stock/screener.html",
        context={
            "date": resolved_date,
            "filters": filters,
            "presets": SCREENER_PRESETS,
            "markets": SCREENER_MARKETS,
            "rs_options": RS_OPTIONS,
            "ma_trend_options": MA_TREND_OPTIONS,
            "ma_rising_options": MA_RISING_OPTIONS,
            "new_high_options": NEW_HIGH_OPTIONS,
            "from_52w_low_options": FROM_52W_LOW_OPTIONS,
            "vol_ratio_options": VOL_RATIO_OPTIONS,
            "marcap_options": MARCAP_OPTIONS,
            "amount_options": AMOUNT_OPTIONS,
        },
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/stocks/screener", response_class=HTMLResponse)
def stock_screener_partial(
    request: Request,
    date: str | None = None,
    q: str | None = None,
    market: str | None = None,
    min_rs: str | None = None,
    rs_accel: str | None = None,
    ma_trend: str | None = None,
    ma_rising: str | None = None,
    new_high: str | None = None,
    from_52w_low: str | None = None,
    vol_ratio: str | None = None,
    marcap: str | None = None,
    min_amount: str | None = None,
    preset: str | None = None,
):
    """HTMX 요청을 받아 복합 조건 스크리닝 결과 테이블 파셜을 렌더링"""
    filters = normalize_screener_params(
        q=q,
        market=market,
        min_rs=min_rs,
        rs_accel=rs_accel,
        ma_trend=ma_trend,
        ma_rising=ma_rising,
        new_high=new_high,
        from_52w_low=from_52w_low,
        vol_ratio=vol_ratio,
        marcap=marcap,
        min_amount=min_amount,
        preset=preset,
    )
    data = get_screener_data(date_str=date, filters=filters)
    return templates.TemplateResponse(
        request=request,
        name="partials/stock/screener_table.html",
        context=data,
        headers=select_partial_cache_headers(date, has_data=bool(data["stocks"])),
    )
