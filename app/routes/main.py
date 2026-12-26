from fastapi import APIRouter

from app.routes.api import api_router
from app.routes.views import views_router

router = APIRouter()
router.include_router(views_router)
router.include_router(api_router)
