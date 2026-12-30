---
name: fastapi-testing
description: Reusable FastAPI testing best practices grounded in official FastAPI documentation (TestClient, dependency_overrides, lifespan, async httpx) plus generic SSR (Jinja2 + HTMX) verification patterns. Use whenever writing, structuring, or reviewing FastAPI route, API, dependency, or SSR/HTMX partial tests—including setting up TestClient fixtures, overriding dependencies, testing HTML responses/partials/headers/redirects, or isolating external I/O boundaries.
---

# FastAPI Testing Best Practices

Reusable testing patterns for FastAPI applications—covering both JSON APIs and Server-Side Rendered (SSR) Hypermedia apps (Jinja2 + HTMX)—grounded in the official [FastAPI Testing Documentation](https://fastapi.tiangolo.com/tutorial/testing/).

For general Python testing fundamentals (layout, `--import-mode=importlib`, fixture scopes, safe `yield` teardowns, `parametrize`, `pytest.approx`, `monkeypatch`), pair this skill with `pytest-best-practices`.

---

## 1. Synchronous `TestClient` (Default)

*Source: [FastAPI Testing Tutorial](https://fastapi.tiangolo.com/tutorial/testing/)*

FastAPI's `TestClient` (backed by `httpx` via Starlette) runs your ASGI app in-process without starting a server. Even when route handlers are `async def`, test functions using `TestClient` should be plain `def` functions (no `await`, no async runner overhead).

### Client Fixture & Lifespan Events
- Use `with TestClient(app) as client:` inside a `yield` fixture when your app defines lifespan/startup/shutdown hooks so resources initialize and tear down cleanly:
  ```python
  import pytest
  from fastapi.testclient import TestClient

  from app.main import app


  @pytest.fixture
  def client():
      with TestClient(app) as test_client:
          yield test_client
  ```
- Pass request data using standard `httpx` parameters: `params={...}` for query strings, `json={...}` for JSON bodies (use `fastapi.encoders.jsonable_encoder` if starting from a Pydantic model), `data={...}` for form submissions, `headers={...}`, and `cookies={...}`.
- **Testing redirects**: pass `follow_redirects=False` and assert both the 3xx status code and `response.headers["location"]` instead of silently following to the target page:
  ```python
  def test_root_redirects(client):
      response = client.get("/", follow_redirects=False)
      assert response.status_code in (302, 307)
      assert response.headers["location"] == "/home"
  ```

---

## 2. Overriding Dependencies (`app.dependency_overrides`)

*Source: [Testing Dependencies with Overrides](https://fastapi.tiangolo.com/advanced/testing-dependencies/)*

When endpoints receive dependencies through `Depends(...)` (e.g., database sessions, auth principals, external service clients), replace them via `app.dependency_overrides` rather than monkeypatching internals. Overrides apply everywhere the dependency is declared (path operations, decorators, and `include_router`).

**Always clear overrides in teardown** so overrides never leak into other tests:

```python
@pytest.fixture
def client(test_session):
    def override_get_session():
        yield test_session

    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
```

---

## 3. Testing SSR (Jinja2 + HTMX) Routes

When FastAPI renders HTML templates and HTMX partials (`TemplateResponse`), verify the **HTTP contract and semantic HTML**, not fragile visual styling.

### Full-Page Shells vs. HTMX Partials
- **Full-page shells**:
  - Assert `response.status_code == 200` and `"text/html" in response.headers["content-type"]`.
  - Assert expected `Cache-Control` (or other response headers) and key structural/hypermedia wiring (e.g., `hx-get="/partials/..."`, page title, initial query state).
- **HTMX partial endpoints (`/partials/*`)**:
  - **Partial purity**: assert the response is a pure HTML fragment with no document wrapper tags:
    ```python
    body = response.text.lower()
    assert "<!doctype html>" not in body
    assert "<html" not in body
    assert "<head" not in body
    assert "<body" not in body
    ```
  - **HTMX headers**: when an endpoint reads `HX-Request` or emits `HX-Trigger`, `HX-Redirect`, `HX-Reswap`, or `HX-Retarget`, send `headers={"HX-Request": "true"}` and assert the response headers explicitly.
  - **Edge caching branches**: test both populated and empty/degraded states to verify `Cache-Control` headers do not cache empty or error responses aggressively.

### Semantic Assertions Over Brittle Selectors
- **Do assert**: HTTP status codes, headers (`Content-Type`, `Cache-Control`, `HX-*`), rendered domain values, badges/status labels, empty-state messages, and key hypermedia attributes (`hx-get`, `hx-target`, `hx-swap`, form `action`).
- **Avoid asserting**: exact full-HTML snapshots or cosmetic CSS utility classes (e.g., Tailwind spacing/color classes), which break on harmless UI tweaks without catching real regressions.

---

## 4. Isolating External I/O Boundaries

- **FastAPI `Depends(...)` dependencies**: use `app.dependency_overrides` (Section 2).
- **Module-level clients / SDK singletons**: when CRUD/service modules import a client directly instead of receiving it via `Depends`, isolate at the boundary with `monkeypatch.setattr` (patching at the lookup site or client method) or a lightweight Fake object.
- **Verify all three paths** for every I/O-backed route or service:
  1. **Happy path**: expected data renders/serializes accurately and forwards the right query parameters to the upstream client.
  2. **Empty / insufficient data**: graceful empty state (no `500`, appropriate cache headers).
  3. **Upstream failure / exception**: controlled fallback or expected HTTP error status (`4xx`/`5xx`).

---

## 5. Async Tests (Only When Needed)

*Source: [FastAPI Async Tests](https://fastapi.tiangolo.com/advanced/async-tests/)*

Reach for `httpx.AsyncClient` only when the test itself must `await` async helpers (such as an async DB client). Do not mix `TestClient` inside `async def` tests.

```python
import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.anyio
async def test_async_endpoint():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        response = await ac.get("/health")
    assert response.status_code == 200
```

- `ASGITransport` does **not** trigger FastAPI lifespan events automatically; if startup/shutdown state is required in async tests, wrap `app` with `asgi-lifespan`'s `LifespanManager(app)`.

---

## 6. What Not to Test with `TestClient`

Leave the following to browser/E2E verification (e.g., Playwright or visual inspection) rather than `TestClient`:
- Visual layout, spacing, responsive breakpoints, and Light/Dark theme contrast.
- Client-side JavaScript reactivity (e.g., Alpine.js drawer/dropdown/filter-chip state transitions).
- Live third-party service connectivity (keep unit/integration tests offline and deterministic).
