from fastapi import APIRouter

from app.routes.views import market, pages, rs

views_router = APIRouter()
views_router.include_router(pages.router)
views_router.include_router(market.router)
views_router.include_router(rs.router)
