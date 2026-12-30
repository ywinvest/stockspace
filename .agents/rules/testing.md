# Testing & Verification Rules (`stockspace`)

This rule defines the project-specific verification strategy for **Stockspace (`stockspace`)**.
For reusable framework mechanics, consult the skills [`pytest-best-practices`](../skills/pytest-best-practices/SKILL.md) and [`fastapi-testing`](../skills/fastapi-testing/SKILL.md).

---

## 1. Hybrid Verification Strategy

Use the right verification method for each layer to maximize accuracy, speed, and token efficiency:

| Layer / Scope | Verification Method | Goal |
|---|---|---|
| **Financial indicators & data transforms** (`scripts/`, `rs.py`, `rsi.py`, `market.py`) | **Automated `pytest`** | Catch numerical, `NaN`, division-by-zero, and boundary regressions deterministically |
| **Domain CRUD & formatting** (`app/crud/`) | **Automated `pytest`** | Verify formatting, breakout flags (`is_52w_high`, `is_all_time_high`), and fallback logic |
| **FastAPI routes, HTMX partials & cache headers** (`app/routes/`) | **Automated `pytest` + `TestClient`** | Verify HTTP contracts, partial purity, `Cache-Control` branches, and rendered data without starting a server |
| **Visual UI, themes, responsive layout & Alpine.js UX** | **AI Agent Direct Verification** (Playwright / browser) | Verify Light/Dark contrast, desktop `navbar` vs mobile `dock`/drawer, client-side state, and live HTMX swaps |

### Spec-Driven Test Authoring
- Derive test cases from canonical requirements in `openspec/specs/` (and active change delta specs in `openspec/changes/<change>/specs/`), not by mirroring implementation internals.
- When fixing a bug, add a regression test that fails before the fix and passes after.

---

## 2. Automated `pytest` Rules (`tests/`)

### Layout & Execution
- Place tests under top-level `tests/` mirroring `app/` and `scripts/` (e.g., `app/crud/market.py` → `tests/crud/test_market.py`, `app/routes/views/market.py` → `tests/routes/test_market.py`).
- Run tests from the repository root with `python -m pytest` (ensures flat-layout `app/` and root modules are importable).
- Prefer `--import-mode=importlib` and strict pytest options (`strict_config`, `strict_markers`, `strict_xfail`) in `pytest.toml` (**do not** add a bare `pyproject.toml` without runtime dependencies, as Vercel's Python runtime prioritizes `pyproject.toml` over `requirements.txt`).

### Tinybird Isolation (`tinybird.client.tinybird`)
- **Never hit live Tinybird endpoints in `pytest`.** Unit and route tests must run completely offline and deterministically.
- Because `app/crud/` imports the `tinybird` singleton directly (`from tinybird.client import tinybird`) and calls `tinybird.<pipe>.query(params)`:
  - Guard against accidental live calls in `tests/conftest.py` (or patch the target pipe's `.query` method via `monkeypatch`).
  - Capture and assert the `params` dictionary forwarded to `.query(params)` (e.g., `target_date`, `market_name`, `limit`).
  - Always cover three Tinybird response cases: **normal `{"data": [...]}`**, **empty or insufficient rows** (e.g., `[]` or `< 2` index rows), and **raised exception** (verifying graceful fallback).

### FastAPI SSR, HTMX Partials & Cache Headers
- Use synchronous `TestClient(app)` from `app.main` (all view/CRUD routes are sync `def`).
- For routes using `SessionDep` (SQLModel), override via `app.dependency_overrides[get_session]` and clear overrides in fixture teardown (`app.dependency_overrides.clear()`).
- Verify:
  - **Redirects**: `/` → `/market`, `/stock` & `/rs` → `/stock/rs` using `follow_redirects=False`.
  - **Partial purity**: `/partials/*` responses must not contain `<!DOCTYPE html>`, `<html`, `<head`, or `<body`.
  - **Edge caching**: test `PAGE_CACHE_HEADERS` on page shells and `select_partial_cache_headers(date, has_data=...)` across both `has_data=True` / `has_data=False` and dated vs. latest requests.
  - **Semantic HTML**: assert key rendered Korean labels, formatted metrics, breakout badges, empty-state messages, and `hx-get` URLs—not brittle Tailwind utility classes.

### Pandas & Financial Indicator Edge Cases
- Build small, deterministic synthetic `pd.DataFrame` fixtures (10–30 rows) rather than fetching live KRX data or reading large CSVs.
- Use `pytest.approx()` or `pd.testing.assert_series_equal(..., rtol=..., atol=...)` for floating-point assertions.
- Parametrize (`@pytest.mark.parametrize` with descriptive `id`s) the following financial edge cases whenever applicable:
  - Insufficient bar history (`len(df) < period` → `NaN`, no crash)
  - Zero or flat price changes (avoid division-by-zero in RSI, RS, and change ratios)
  - Missing values (`None`, `NaN`, `0` market cap / amount → `"정보없음"` or safe defaults)
  - Exact breakout boundaries (`close == prev_high_52w` → `False`, `close > prev_high_52w` → `True`; same for `prev_high_all_time`)

---

## 3. AI Agent Direct Testing Rules (UI / Browser Verification)

Use AI direct verification (local FastAPI server + Playwright via `webapp-testing` or browser inspection) **after `pytest` passes** when a change touches templates (`app/templates/`), CSS/DaisyUI styling, Alpine.js behavior, or HTMX wiring:

1. **Responsive Viewports**: Inspect both **desktop** (`navbar` top navigation, full tables) and **mobile** (`dock` bottom bar, horizontal chip scrolling, slide-over drawer).
2. **Theme Contrast**: Verify both **Light** (`data-theme="light"`) and **Dark** (`data-theme="dark"`) themes render with legible text, badges, and table borders.
3. **Client-Side State (Alpine.js)**: Verify interactive controls that `TestClient` cannot execute (drawer open/close, filter chip toggles, client-side sorting/filtering, theme persistence).
4. **Live HTMX & Console Health**: Check browser console logs and network tab for JS runtime errors, failed requests, or HTMX swap errors (`htmx:afterSwap`, `htmx:responseError`).
5. **Scope Discipline**: Do not repeat exhaustive data/edge-case verification manually in the browser if it belongs in `pytest`—keep AI browser checks focused on visual, layout, and interactive behavior.
