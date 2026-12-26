from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.api.deps import templates
from app.crud.rs import get_rs_table_data

router = APIRouter(prefix="/partials/stocks", tags=["rs"], include_in_schema=False)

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


@router.get("/rs", response_class=HTMLResponse)
def get_rs_table(
    request: Request,
    date: str | None = None,
):
    """HTMX 요청을 받아 해당 날짜의 전체 RS 데이터를 읽고 table partial을 렌더링"""
    stocks = get_rs_table_data(date_str=date)
    return templates.TemplateResponse(
        request=request,
        name="partials/table.html",
        context={"stocks": stocks},
        headers=_select_cache_headers(date, stocks),
    )
