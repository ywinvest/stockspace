from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.deps import templates
from app.routes.views._cache import PAGE_CACHE_HEADERS

router = APIRouter(tags=["coming-soon"], include_in_schema=False)


@router.get("/sector", response_class=HTMLResponse)
async def sector_coming_soon(request: Request):
    """섹터 준비중 페이지 서빙"""
    return templates.TemplateResponse(
        request=request,
        name="pages/sector.html",
        context={},
        headers=PAGE_CACHE_HEADERS,
    )


@router.get("/strategy", response_class=HTMLResponse)
async def strategy_coming_soon(request: Request):
    """전략 준비중 페이지 서빙"""
    return templates.TemplateResponse(
        request=request,
        name="pages/strategy.html",
        context={},
        headers=PAGE_CACHE_HEADERS,
    )
