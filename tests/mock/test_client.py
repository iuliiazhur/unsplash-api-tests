"""Checks of the test client itself. No network: Unsplash responses are simulated."""

import allure
import pytest
import responses

from api.client import BASE_URL, RateLimitExceededError, UnsplashClient, errors, rate_limit

pytestmark = allure.feature("Test client (mock)")

SEARCH_URL = BASE_URL + "/search/photos"


@responses.activate
@allure.title("Access key is sent in the Authorization header")
def test_key_in_header():
    responses.get(
        SEARCH_URL,
        json={"total": 0, "total_pages": 0, "results": []},
        match=[responses.matchers.header_matcher({"Authorization": "Client-ID my-key"})],
    )

    assert UnsplashClient("my-key").search_photos("street").status_code == 200


@responses.activate
@allure.title("Without a key no Authorization header is sent")
def test_no_key_no_header():
    responses.get(SEARCH_URL, json={})

    UnsplashClient("").search_photos("street")

    assert "Authorization" not in responses.calls[0].request.headers


@responses.activate
@allure.title("Search parameters are sent as query parameters")
def test_search_params():
    responses.get(
        SEARCH_URL,
        json={},
        match=[
            responses.matchers.query_param_matcher(
                {"query": "street", "orientation": "portrait", "per_page": "5"}
            )
        ],
    )

    assert UnsplashClient("k").search_photos("street", orientation="portrait", per_page=5).status_code == 200


@responses.activate
@allure.title("Access key is hidden in logs")
def test_key_hidden_in_logs(caplog):
    responses.get(SEARCH_URL, json={"echo": "secret-key"})
    client = UnsplashClient("secret-key")

    client.get("/search/photos", client_id="secret-key")

    assert "secret-key" not in caplog.text
    assert "***" in caplog.text


@responses.activate
@allure.title("Error texts are read from the errors list")
def test_errors_parsing():
    responses.get(SEARCH_URL, status=400, json={"errors": ["query is missing"]})
    responses.get(SEARCH_URL, status=500, body="Internal Server Error")

    client = UnsplashClient("k")
    assert errors(client.search_photos()) == ["query is missing"]
    assert errors(client.search_photos()) == []


@responses.activate
@allure.title("Rate limit headers are read; missing headers give None")
def test_rate_limit_parsing():
    responses.get(SEARCH_URL, json={}, headers={"X-Ratelimit-Limit": "50", "X-Ratelimit-Remaining": "42"})
    responses.get(SEARCH_URL, json={})

    client = UnsplashClient("k")
    assert rate_limit(client.search_photos("a")) == (50, 42)
    assert rate_limit(client.search_photos("a")) is None


@responses.activate
@pytest.mark.parametrize(
    "status, body",
    [(429, "Rate Limit Exceeded"), (403, "Rate Limit Exceeded")],
    ids=["429", "403 with text"],
)
@allure.title("Rate limit response raises RateLimitExceededError")
def test_rate_limit_exceeded(status, body):
    responses.get(SEARCH_URL, status=status, body=body)

    with pytest.raises(RateLimitExceededError, match="50 requests per hour"):
        UnsplashClient("k").search_photos("street")


@responses.activate
@allure.title("403 without the rate limit text is returned as a normal response")
def test_forbidden_is_not_rate_limit():
    responses.get(SEARCH_URL, status=403, json={"errors": ["OAuth error: The access token is invalid"]})

    assert UnsplashClient("k").search_photos("street").status_code == 403
