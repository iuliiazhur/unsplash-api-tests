import logging
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

from api.client import UnsplashClient
from tests import helpers

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

ACCESS_KEY = os.getenv("UNSPLASH_ACCESS_KEY", "")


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
