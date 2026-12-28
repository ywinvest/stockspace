from fastapi import APIRouter
from fastapi.responses import RedirectResponse

from app.routes.views.stock import new_highs, rs, screener

router = APIRouter(tags=["stock"], include_in_schema=False)


@router.get("/stock")
@router.get("/rs")
async def stock_index(date: str | None = None):
    """종목 기본 경로(/stock) 및 구 경로(/rs) 접속 시 /stock/rs 로 리다이렉트"""
    target_url = f"/stock/rs?date={date}" if date else "/stock/rs"
    return RedirectResponse(url=target_url)


router.include_router(rs.router)
router.include_router(new_highs.router)
router.include_router(screener.router)
