from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.stock import get_latest_rs_date
from app.crud.stock.new_highs import get_new_highs_dashboard_data
from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS, select_partial_cache_headers

router = APIRouter(tags=["stock-new-highs"], include_in_schema=False)


@router.get("/stock/new-highs", response_class=HTMLResponse)
def stock_new_highs_dashboard(
    request: Request,
    date: str | None = None,
):
    """신고가 대시보드 페이지 셸 서빙"""
    resolved_date = date or get_latest_rs_date()
    return templates.TemplateResponse(
        request=request,
        name="pages/stock/new_highs.html",
        context={"date": resolved_date},
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/stocks/new-highs", response_class=HTMLResponse)
def get_new_highs_content(
    request: Request,
    date: str | None = None,
):
    """HTMX 요청을 받아 해당 날짜의 시장 신고가 현황·20일 추이 및 종목 목록 파셜을 렌더링"""
    dashboard = get_new_highs_dashboard_data(date_str=date)
    return templates.TemplateResponse(
        request=request,
        name="partials/stock/new_highs_content.html",
        context=dashboard,
        headers=select_partial_cache_headers(date, has_data=bool(dashboard["stocks"])),
    )
