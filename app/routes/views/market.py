from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.market import get_market_dashboard_data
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
        context.get("kospi", {}).get("close") or context.get("kosdaq", {}).get("close")
    )
    return templates.TemplateResponse(
        request=request,
        name="partials/market_status.html",
        context=context,
        headers=select_partial_cache_headers(date, has_data=has_data),
    )
