from fastapi import APIRouter
from fastapi.responses import RedirectResponse

from app.routes.views import coming_soon, market, sector, shells, stock

views_router = APIRouter(include_in_schema=False)


@views_router.get("/")
async def index():
    """루트 경로 접속 시 /market 으로 리다이렉트"""
    return RedirectResponse(url="/market")


views_router.include_router(market.router)
views_router.include_router(stock.router)
views_router.include_router(sector.router)
views_router.include_router(coming_soon.router)
views_router.include_router(shells.router)
