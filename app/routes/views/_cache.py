"""Shared Cache-Control header policies for SSR page shells and HTMX partials."""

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


def select_partial_cache_headers(date: str | None, *, has_data: bool) -> dict[str, str]:
    """Return edge cache headers differentiated by explicit date vs latest vs empty payload."""
    if not has_data:
        return NO_STORE_HEADERS
    if date:
        return DATED_PARTIAL_CACHE_HEADERS
    return LATEST_PARTIAL_CACHE_HEADERS
