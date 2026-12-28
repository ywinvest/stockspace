from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.stock import get_latest_rs_date
from app.crud.stock.rs import get_rs_dashboard_data
from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS, select_partial_cache_headers

router = APIRouter(tags=["stock-rs"], include_in_schema=False)


@router.get("/stock/rs", response_class=HTMLResponse)
def stock_rs_dashboard(request: Request, date: str | None = None):
    """종목 상대강도(RS) 대시보드 페이지 셸 서빙 (날짜별 캐시 키 분리를 위해 최신 거래일 주입)"""
    resolved_date = date or get_latest_rs_date()
    return templates.TemplateResponse(
        request=request,
        name="pages/stock/rs.html",
        context={"date": resolved_date},
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/stocks/rs", response_class=HTMLResponse)
def get_rs_content(
    request: Request,
    date: str | None = None,
):
    """HTMX 요청을 받아 해당 날짜의 RS 80+ 요약 카드·20일 추이 및 종목 목록 파셜을 렌더링"""
    dashboard = get_rs_dashboard_data(date_str=date)
    return templates.TemplateResponse(
        request=request,
        name="partials/stock/rs_content.html",
        context=dashboard,
        headers=select_partial_cache_headers(date, has_data=bool(dashboard["stocks"])),
    )
