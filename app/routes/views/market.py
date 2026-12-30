from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.market import (
    RANKING_MARKETS,
    RANKING_TABS,
    get_market_dashboard_data,
    get_market_ranking_data,
    normalize_ranking_params,
)
from app.crud.stock import get_latest_rs_date
from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS, select_partial_cache_headers

router = APIRouter(tags=["market"], include_in_schema=False)


@router.get("/market", response_class=HTMLResponse)
def market_dashboard(request: Request, date: str | None = None):
    """시장 상황 대시보드 페이지 셸 서빙"""
    resolved_date = date or get_latest_rs_date()
    return templates.TemplateResponse(
        request=request,
        name="pages/market.html",
        context={"date": resolved_date},
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/markets/status", response_class=HTMLResponse)
def market_status(request: Request, date: str | None = None):
    """HTMX 요청을 받아 KOSPI/KOSDAQ 시장 상태 및 RS Top 5 파셜을 렌더링"""
    context = get_market_dashboard_data(date_str=date)
    has_data = bool(
        (context.get("kospi") or {}).get("close")
        or (context.get("kosdaq") or {}).get("close")
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/market_status.html",
        context=context,
        headers=select_partial_cache_headers(date, has_data=has_data),
    )


@router.get("/market/ranking", response_class=HTMLResponse)
def market_ranking(
    request: Request,
    date: str | None = None,
    tab: str | None = None,
    market: str | None = None,
):
    """시장 랭킹 페이지 셸 서빙"""
    resolved_date = date or get_latest_rs_date()
    safe_tab, safe_market = normalize_ranking_params(tab, market)
    return templates.TemplateResponse(
        request=request,
        name="pages/market/ranking.html",
        context={
            "date": resolved_date,
            "tab": safe_tab,
            "market": safe_market,
            "ranking_tabs": RANKING_TABS,
            "ranking_markets": RANKING_MARKETS,
        },
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/markets/ranking", response_class=HTMLResponse)
def market_ranking_partial(
    request: Request,
    date: str | None = None,
    tab: str | None = None,
    market: str | None = None,
):
    """HTMX 요청을 받아 기준 탭·시장별 Top 50 랭킹 테이블 파셜을 렌더링"""
    context = get_market_ranking_data(
        date_str=date,
        tab=tab,
        market_name=market,
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/market/ranking_table.html",
        context=context,
        headers=select_partial_cache_headers(date, has_data=bool(context["stocks"])),
    )
