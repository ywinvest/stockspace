"""Sample JSON REST API router for future /api/v1/* endpoints.

Use this module as a reference template when adding JSON endpoints:
- Declare a Pydantic BaseModel return type for validation, filtering, and OpenAPI docs.
- Keep route handlers thin: delegate queries/transformations to `app/crud/`.
- Use plain `def` for sync/blocking I/O (Tinybird, SQLModel); use `async def` only for non-blocking handlers.
"""

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/health", tags=["health"])


class HealthResponse(BaseModel):
    status: str


@router.get("")
async def health_check() -> HealthResponse:
    """Service liveness check (sample JSON REST endpoint)."""
    return HealthResponse(status="ok")
