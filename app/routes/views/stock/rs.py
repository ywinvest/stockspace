from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.crud.stock.rs import get_latest_rs_date, get_rs_table_data
from app.deps import templates

router = APIRouter(tags=["stock-rs"], include_in_schema=False)

PAGE_CACHE_HEADERS = {
    "Cache-Control": "public, s-maxage=300, stale-while-revalidate=600"
}
DATED_PARTIAL_CACHE_HEADERS = {
    "Cache-Control": "public, s-maxage=43200, stale-while-revalidate=86400"
}
LATEST_PARTIAL_CACHE_HEADERS = {
    "Cache-Control": "public, s-maxage=300, stale-while-revalidate=600"
}
NO_STORE_HEADERS = {
    "Cache-Control": "no-store"
}


def _select_cache_headers(date: str | None, stocks: list[dict]) -> dict[str, str]:
    if not stocks:
        return NO_STORE_HEADERS
    if date:
        return DATED_PARTIAL_CACHE_HEADERS
    return LATEST_PARTIAL_CACHE_HEADERS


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
def get_rs_table(
    request: Request,
    date: str | None = None,
):
    """HTMX 요청을 받아 해당 날짜의 전체 RS 데이터를 읽고 table partial을 렌더링"""
    stocks = get_rs_table_data(date_str=date)
    return templates.TemplateResponse(
        request=request,
        name="partials/stock/rs_table.html",
        context={"stocks": stocks},
        headers=_select_cache_headers(date, stocks),
    )
