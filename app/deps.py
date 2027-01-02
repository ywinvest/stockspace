from typing import TYPE_CHECKING, Annotated
from fastapi import Depends
from fastapi.templating import Jinja2Templates

from app.core.config import TEMPLATES_DIR, VERCEL_ANALYTICS_ENABLED

if TYPE_CHECKING:
    from sqlmodel import Session
    from app.core.db import get_session

    SessionDep = Annotated[Session, Depends(get_session)]

MENU_BADGES: dict[str, str] = {
    "ranking": "N",
    "rs": "U",
    "new_highs": "N",
    "screener": "N",
    "sector": "N",
}

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
templates.env.globals["menu_badges"] = MENU_BADGES
templates.env.globals["vercel_analytics_enabled"] = VERCEL_ANALYTICS_ENABLED


def __getattr__(name: str):
    if name == "SessionDep":
        from sqlmodel import Session
        from app.core.db import get_session

        return Annotated[Session, Depends(get_session)]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

