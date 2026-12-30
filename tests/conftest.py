import pytest
from fastapi.testclient import TestClient

from app.main import app
from tinybird.client import tinybird

_TINYBIRD_PIPES = (
    "top_rs_stocks",
    "latest_rs_date",
    "all_rs_stocks",
    "latest_market_indices",
    "new_high_stocks",
    "new_high_breadth_history",
    "market_ranking_stocks",
    "rs_leader_stocks",
    "screen_stocks",
)


@pytest.fixture(autouse=True)
def block_live_tinybird_queries(monkeypatch):
    """Fail fast if any test attempts an unmocked live Tinybird query."""

    def _forbid_query(pipe_name: str):
        def _blocked(*args, **kwargs):
            raise AssertionError(
                f"Unmocked live Tinybird query blocked: tinybird.{pipe_name}.query()"
            )

        return _blocked

    for pipe_name in _TINYBIRD_PIPES:
        pipe = getattr(tinybird, pipe_name, None)
        if pipe is not None:
            monkeypatch.setattr(pipe, "query", _forbid_query(pipe_name))


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
