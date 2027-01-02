from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.sector import (
    SECTOR_MARKETS,
    get_sector_overview_data,
    get_sector_stocks_data,
    normalize_sector_market,
)
from app.crud.stock import get_latest_rs_date
from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS, select_partial_cache_headers

router = APIRouter(tags=["sector"], include_in_schema=False)


@router.get("/sector", response_class=HTMLResponse)
def sector_dashboard(
    request: Request,
    date: str | None = None,
    market: str | None = None,
):
    """섹터 대시보드 페이지 셸 서빙"""
    resolved_date = date or get_latest_rs_date()
    safe_market = normalize_sector_market(market)
    return templates.TemplateResponse(
        request=request,
        name="pages/sector.html",
        context={
            "date": resolved_date,
            "market": safe_market,
            "sector_markets": SECTOR_MARKETS,
        },
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/sectors/overview", response_class=HTMLResponse)
def sector_overview_partial(
    request: Request,
    date: str | None = None,
    market: str | None = None,
):
    """HTMX 요청을 받아 WICS 섹터 트리맵 및 산업군 랭킹 테이블 파셜을 렌더링"""
    context = get_sector_overview_data(date_str=date, market_name=market)
    return templates.TemplateResponse(
        request=request,
        name="partials/sector/overview.html",
        context=context,
        headers=select_partial_cache_headers(date, has_data=context["has_data"]),
    )


@router.get("/partials/sectors/stocks", response_class=HTMLResponse)
def sector_stocks_partial(
    request: Request,
    date: str | None = None,
    industry_group_code: str | None = None,
    industry_code: str | None = None,
    sector_code: str | None = None,
    market: str | None = None,
):
    """HTMX 요청을 받아 특정 WICS 산업군/업종/섹터 소속 종목 드릴다운 파셜을 렌더링"""
    context = get_sector_stocks_data(
        date_str=date,
        industry_group_code=industry_group_code,
        industry_code=industry_code,
        sector_code=sector_code,
        market_name=market,
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/sector/stocks_panel.html",
        context=context,
        headers=select_partial_cache_headers(date, has_data=bool(context["stocks"])),
    )
