from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.crud.market import (
    RANKING_MARKETS,
    RANKING_TABS,
    normalize_ranking_params,
)
from app.crud.sector import SECTOR_MARKETS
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
    normalize_screener_params,
)
from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS

router = APIRouter(tags=["shells"], include_in_schema=False)


@router.get("/partials/shells/{tab_key}", response_class=HTMLResponse)
def get_page_shell(
    request: Request,
    tab_key: str,
    date: str | None = None,
):
    """모바일 ViewPager 인접 탭 프리로드를 위한 경량 페이지 셸 파셜 반환"""
    if tab_key == "strategy":
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/strategy.html",
            context={},
            headers=PAGE_CACHE_HEADERS,
        )

    resolved_date = date or get_latest_rs_date()

    if tab_key == "sector":
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/sector.html",
            context={
                "date": resolved_date,
                "market": "ALL",
                "sector_markets": SECTOR_MARKETS,
            },
            headers=PAGE_CACHE_HEADERS,
        )

    if tab_key == "market":
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/market.html",
            context={"date": resolved_date},
            headers=PAGE_CACHE_HEADERS,
        )

    if tab_key == "ranking":
        safe_tab, safe_market = normalize_ranking_params(None, None)
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/ranking.html",
            context={
                "date": resolved_date,
                "tab": safe_tab,
                "market": safe_market,
                "ranking_tabs": RANKING_TABS,
                "ranking_markets": RANKING_MARKETS,
            },
            headers=PAGE_CACHE_HEADERS,
        )

    if tab_key == "rs":
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/rs.html",
            context={"date": resolved_date},
            headers=PAGE_CACHE_HEADERS,
        )

    if tab_key == "new_highs":
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/new_highs.html",
            context={"date": resolved_date},
            headers=PAGE_CACHE_HEADERS,
        )

    if tab_key == "screener":
        filters = normalize_screener_params()
        return templates.TemplateResponse(
            request=request,
            name="partials/shells/screener.html",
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

    raise HTTPException(status_code=404, detail="Unknown shell tab")
