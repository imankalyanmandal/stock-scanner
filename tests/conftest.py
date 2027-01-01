"""The daily workflow runs these tests in the live repository just before the scan, so a test must never write
to the real trade files."""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _snapshot():
    files = [p for d in ("reports", "data") for p in (ROOT / d).glob("**/*")
             if p.is_file() and p.suffix in (".csv", ".json", ".html") and "research" not in p.parts]
    return {str(p.relative_to(ROOT)): (p.stat().st_mtime_ns, p.stat().st_size) for p in files}


@pytest.fixture(autouse=True)
def live_files_stay_untouched():
    before = _snapshot()
    yield
    after = _snapshot()
    changed = sorted(k for k in before.keys() | after.keys() if before.get(k) != after.get(k))
    assert not changed, f"a test wrote to live files: {changed}"


@pytest.fixture(autouse=True)
def no_live_nse_calls(monkeypatch):
    """NSE blocks heavy users, so tests must never reach its MCP server."""
    def blocked(*a, **k):
        raise AssertionError("a test called NSE's MCP server")
    monkeypatch.setattr("requests.Session.post", blocked)
