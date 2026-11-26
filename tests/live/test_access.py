import allure

from api.client import UnsplashClient, errors, rate_limit
from tests.helpers import random_query

pytestmark = allure.feature("Access key")


@allure.title("Wrong access key returns 401")
def test_wrong_key():
    response = UnsplashClient("wrong-key-123").search_photos("street")

    assert response.status_code == 401
    assert errors(response)


@allure.title("Request without access key returns 401")
def test_no_key():
    response = UnsplashClient("").search_photos("street")

    assert response.status_code == 401


@allure.title("Rate limit headers are present and have sensible values")
def test_rate_limit_headers(api):
    # Same requests look cached and do not lower the counter, so one request is checked.
    # See OBSERVATIONS.md #4
    headers = rate_limit(api.search_photos(random_query(), per_page=1, page=2))

    assert headers, "X-Ratelimit-Limit / X-Ratelimit-Remaining headers are missing"
    limit, remaining = headers
    assert limit > 0
    assert 0 <= remaining <= limit
