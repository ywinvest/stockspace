---
name: pytest-best-practices
description: Official pytest best practices grounded in docs.pytest.org (Good Integration Practices, Anatomy of a Test, Fixtures, Assertions, Parametrization, and Monkeypatching). Use whenever writing, structuring, configuring, reviewing, or debugging Python tests with pytest—including setting up tests/ or pyproject.toml/pytest.toml, designing fixtures or conftest.py, writing parametrized or exception tests, mocking with monkeypatch/pytest-mock, or diagnosing flaky or leaky tests.
---

# pytest Best Practices

Authoritative pytest guidelines distilled directly from the official pytest documentation (`docs.pytest.org`, stable 9.x). Follow these principles to keep test suites fast, isolated, readable, and free of subtle import or teardown bugs.

---

## 1. Layout, Import Mode & Configuration

*Source: [Good Integration Practices](https://docs.pytest.org/en/stable/explanation/goodpractices.html)*

### Test Layout & Naming
- Place tests outside application code in a top-level `tests/` directory mirroring the package structure (e.g., `app/crud/market.py` → `tests/crud/test_market.py`).
- Follow standard discovery conventions: `test_*.py` files, `test_<behavior>()` functions, and `Test<Subject>` classes (without `__init__`) only when grouping tests that share class-scoped fixtures.
- Avoid putting `__init__.py` inside `tests/` unless required—with `importlib` mode, test modules do not need to be packages to avoid name collisions.

### Recommended Configuration (`pyproject.toml` / `pytest.toml`)
For new projects, pytest officially recommends `--import-mode=importlib` (so pytest does not mutate `sys.path` or suffer duplicate module name collisions) and strict mode options to catch typos in markers, config keys, and parametrization IDs early:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["--import-mode=importlib"]
# Enable strictness (pytest 9.0+ supports `strict = true` as a shorthand when pytest is pinned)
strict_config = true
strict_markers = true
strict_xfail = true
```

- **Flat layout (e.g., `app/` at repo root without editable install)**: invoke via `python -m pytest` (or configure `pythonpath = ["."]`) so the repository root is on `sys.path`.
- **Linting pytest usage**: enable Ruff's `PT` (`flake8-pytest-style`) rules to catch fixture, marker, and assertion mistakes automatically.
- **Never** run tests via deprecated `python setup.py test` or `pytest-runner`.

---

## 2. Anatomy of a Test (Arrange–Act–Assert–Cleanup)

*Source: [Anatomy of a test](https://docs.pytest.org/en/stable/explanation/anatomy.html)*

Structure every test around four clear phases:
1. **Arrange**: Prepare inputs, state, and fixtures.
2. **Act**: Execute **one** state-changing action (typically a single function/method call or HTTP request).
3. **Assert**: Inspect the observable outcome (return value, state change, raised exception, or response).
4. **Cleanup**: Restore external state automatically via fixtures (`yield`, `tmp_path`, `monkeypatch`)—never rely on manual cleanup at the end of a test body, which is skipped if an assertion fails.

**Test observable behavior, not implementation details.** Assert *what* the system produced or changed, not *how* private helpers were called internally. Tests coupled to internals break during harmless refactors and give false confidence.

---

## 3. Fixtures & Safe Teardowns

*Source: [How to use fixtures](https://docs.pytest.org/en/stable/how-to/fixtures.html)*

### Scope & Placement
- Use the **narrowest scope needed**: `function` (default) > `class` > `module` > `package` > `session`.
- **Never put mutable state in `module` or `session`-scoped fixtures**—mutations leak across tests and create order-dependent flakiness.
- Put shared fixtures in `conftest.py` at the lowest directory level that needs them (not everything belongs in the root `conftest.py`).
- Use `autouse=True` sparingly—only for invariants every test in that scope truly requires (e.g., blocking outbound network calls).

### Safe `yield` Teardown Rule (One State Change per Fixture)
Use `yield` fixtures for setup/teardown. Pytest runs teardowns in reverse (LIFO) order.

**Critical rule from pytest docs**: limit each `yield` fixture to **a single state-changing action** paired with its cleanup. If a single mega-fixture performs three setup steps and step 2 raises an exception, pytest will **not** run the code after `yield`, leaking step 1's resource. Splitting them into composable fixtures guarantees that any completed fixture is still torn down:

```python
@pytest.fixture
def temp_user(admin_client):
    user = admin_client.create_user()
    yield user
    admin_client.delete_user(user)  # Always runs even if downstream fixtures fail
```

### Factory-as-Fixture Pattern
When a single test needs multiple instances with different parameters (or needs to track and clean up dynamically created records), return a factory callable instead of a static object:

```python
@pytest.fixture
def make_stock_row():
    def _make(code: str = "005930", close: float = 70000.0, **overrides) -> dict:
        return {"code": code, "close": close, **overrides}

    return _make
```

---

## 4. Assertions, Floats & Exceptions

*Source: [How to write and report assertions](https://docs.pytest.org/en/stable/how-to/assert.html)*

- **Use plain `assert`**: pytest rewrites `assert` statements to show rich diffs for dicts, sets, lists, and long strings. Never `return` a boolean from a test (pytest ignores return values and emits `PytestReturnNotNoneWarning`).
- **Floating-point & array comparisons**: use `pytest.approx()` instead of manual epsilon checks (`abs(a - b) < tol`). It works on scalars, dicts, lists, and NumPy arrays, and handles `NaN` comparisons cleanly:
  ```python
  assert result == pytest.approx(0.3, rel=1e-6)
  ```
- **Expected exceptions**: always use the `with pytest.raises(...)` context manager (not the legacy callable form) and pass `match=r"..."` to verify the error message so unrelated exceptions of the same type do not silently pass:
  ```python
  with pytest.raises(ValueError, match=r"period must be positive"):
      compute_rsi(prices, period=0)
  ```
  - `pytest.raises(BaseExc)` matches subclasses too; if the exact class matters, assert `excinfo.type is ExpectedError`.
  - For `ExceptionGroup`, use `pytest.RaisesGroup(...)` (available in modern pytest) rather than `excinfo.group_contains()`, which misses unexpected extra exceptions in the group.
- **Expected warnings**: use `with pytest.warns(UserWarning, match=...):`.
- **`pytest.raises` vs `xfail`**: use `pytest.raises()` for exceptions your code is *supposed* to raise; reserve `@pytest.mark.xfail(raises=...)` for documenting known unfixed bugs.

---

## 5. Parametrization

*Source: [How to parametrize fixtures and test functions](https://docs.pytest.org/en/stable/how-to/parametrize.html)*

- Use `@pytest.mark.parametrize` for input matrices and boundary cases (empty inputs, `None`, `0`, `NaN`, threshold boundaries) instead of copy-pasting tests or looping inside one test (a loop stops at the first failure and hides the rest).
- Provide readable test IDs via `pytest.param(..., id="...")` or `ids=[...]` so failure reports immediately explain which scenario broke:
  ```python
  @pytest.mark.parametrize(
      ("prev_high", "close", "expected"),
      [
          pytest.param(100.0, 100.0, False, id="equal-to-prev-high"),
          pytest.param(100.0, 100.5, True, id="breaks-prev-high"),
          pytest.param(None, 100.5, False, id="missing-prev-high"),
      ],
  )
  def test_is_52w_high(prev_high, close, expected):
      assert is_52w_high(prev_high, close) is expected
  ```
- **Immutability pitfall**: pytest passes parametrized values **as-is without copying**. Never mutate a list or dict passed directly from `@pytest.mark.parametrize`; copy it inside the test or pass immutable tuples / construct fresh objects via a factory.
- Stack multiple `@pytest.mark.parametrize` decorators when you intentionally want their Cartesian product.

---

## 6. Isolation, Monkeypatching & Built-in Fixtures

*Source: [How to monkeypatch/mock modules and environments](https://docs.pytest.org/en/stable/how-to/monkeypatch.html)*

- **Prefer explicit dependency injection over monkeypatching** for code you own; use monkeypatching or fakes at external boundaries (network, filesystem, clock, env vars).
- **Use built-in `monkeypatch`** (or `pytest-mock`'s `mocker`) rather than raw `unittest.mock.patch`—all patches automatically revert on teardown:
  - `monkeypatch.setattr(target, "attr", value)` — **patch where the name is looked up**, not where it is defined (e.g., if `app/crud/market.py` does `from tinybird.pipes import get_market`, patch `app.crud.market.get_market`).
  - `monkeypatch.setenv("VAR", "val")` / `monkeypatch.delenv("VAR", raising=False)` for environment variables.
  - `monkeypatch.setitem(config_dict, "key", "val")` for global dictionaries.
  - Avoid patching Python builtins (`open`, `compile`) or stdlib internals used by pytest; if unavoidable, scope it tightly with `with monkeypatch.context() as m:`.
- **Filesystem**: always use the built-in `tmp_path` (`pathlib.Path`) fixture instead of `tempfile`—pytest isolates and cleans up directories automatically.
- **Stdout/Logging**: use `capsys` for stdout/stderr and `caplog` for Python `logging` assertions.
- **Guard against accidental network calls**: consider an `autouse=True` fixture in `conftest.py` (or `pytest-socket`) in unit test suites so unmocked HTTP calls fail fast instead of hitting live services.

---

## 7. Quick Pre-Commit Test Checklist

- [ ] Tests are runnable in isolation and in any order (no shared mutable state across tests).
- [ ] Every external I/O boundary (HTTP, DB, clock, env vars, filesystem) is controlled via fixtures, fakes, `tmp_path`, or `monkeypatch`.
- [ ] Happy path, boundary/edge cases, and error paths are covered using `@pytest.mark.parametrize` with clear `id`s.
- [ ] Floating-point checks use `pytest.approx()`, and exception checks use `pytest.raises(..., match=...)`.
- [ ] Each `yield` fixture performs at most one state-changing setup step paired with its teardown.
