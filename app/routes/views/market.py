from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.market import get_market_dashboard_data
from app.deps import templates

router = APIRouter(tags=["market"], include_in_schema=False)

PAGE_CACHE_HEADERS = {
    "Cache-Control": "public, s-maxage=300, stale-while-revalidate=600"
}
PARTIAL_CACHE_HEADERS = {
    "Cache-Control": "public, s-maxage=300, stale-while-revalidate=600"
}


@router.get("/market", response_class=HTMLResponse)
async def market_dashboard(request: Request):
    """시장 상황 대시보드 페이지 셸 서빙"""
    return templates.TemplateResponse(
        request=request,
        name="pages/market.html",
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/partials/markets/status", response_class=HTMLResponse)
def market_status(request: Request):
    """HTMX 요청을 받아 KOSPI/KOSDAQ 시장 상태 및 RS Top 5 파셜을 렌더링"""
    context = get_market_dashboard_data()
    return templates.TemplateResponse(
        request=request,
        name="partials/market_status.html",
        context=context,
        headers=PARTIAL_CACHE_HEADERS,
    )
