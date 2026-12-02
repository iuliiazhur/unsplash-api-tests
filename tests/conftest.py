import logging
import os
import platform
from pathlib import Path

import pytest
from dotenv import load_dotenv

from api.client import BASE_URL, RateLimitExceededError, UnsplashClient
from tests import helpers

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

ACCESS_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "")

RATE_LIMIT_STOP_MESSAGE = (
    "Unsplash rate limit is used up (50 requests per hour). The run is stopped: "
    "the remaining live tests would fail with the same error. Wait up to an hour and run the tests again."
)


def pytest_sessionstart(session):
    """Write environment.properties so the Allure report shows what the run was made against."""
    alluredir = session.config.getoption("--alluredir", default=None) or "allure-results"
    path = Path(alluredir)
    path.mkdir(parents=True, exist_ok=True)
    properties = {
        "API.base_url": BASE_URL,
        "Python.version": platform.python_version(),
        "Test.data.seed": helpers.SEED,
        # only whether the key is set, never the key itself
        "Unsplash.key.set": "yes" if ACCESS_KEY else "no",
    }
    lines = [f"{name}={value}" for name, value in properties.items()]
    (path / "environment.properties").write_text("\n".join(lines) + "\n", encoding="utf-8")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Stop the whole run at the first RateLimitExceededError (in a test or in a fixture)."""
    yield
    if call.excinfo is not None and call.excinfo.errisinstance(RateLimitExceededError):
        item.session.shouldstop = RATE_LIMIT_STOP_MESSAGE


def pytest_report_header():
    return [
        f"Test data seed: {helpers.SEED} (repeat with TEST_SEED={helpers.SEED})",
        f"Unsplash key: {'set' if ACCESS_KEY else 'NOT SET, live tests will be skipped'}",
    ]


def pytest_collection_modifyitems(items):
    for item in items:
        folder = Path(str(item.fspath)).parent.name
        if folder == "live":
            item.add_marker(pytest.mark.live)
            if not ACCESS_KEY:
                item.add_marker(pytest.mark.skip(reason="UNSPLASH_ACCESS_KEY is not set"))
        elif folder == "mock":
            item.add_marker(pytest.mark.mock)


@pytest.fixture(scope="session")
def api():
    return UnsplashClient(ACCESS_KEY)
