import json
import logging

import allure
import requests

BASE_URL = "https://api.unsplash.com"

log = logging.getLogger("unsplash")


class RateLimitExceededError(Exception):
    """Unsplash refused the request because the hourly request limit is used up."""


def is_rate_limited(response):
    """Unsplash answers 429, or 403 with the text "Rate Limit Exceeded", when the limit is used up."""
    if response.status_code == 429:
        return True
    return response.status_code == 403 and "rate limit exceeded" in response.text.lower()


class UnsplashClient:
    """Small wrapper around the Unsplash API. Every request and response is attached to the Allure report."""

    def __init__(self, access_key, base_url=BASE_URL):
        self.access_key = access_key
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers["Accept-Version"] = "v1"
        if access_key:
            self.session.headers["Authorization"] = f"Client-ID {access_key}"

    def get(self, path, **params):
        response = self.session.get(self.base_url + path, params=params, timeout=30)
        self._report(response)
        if is_rate_limited(response):
            raise RateLimitExceededError(
                f"Unsplash rate limit exceeded (HTTP {response.status_code}): "
                "the limit of 50 requests per hour is used up. Wait up to an hour and run the tests again."
            )
        return response

    def search_photos(self, query=None, **filters):
        params = dict(filters)
        if query is not None:
            params["query"] = query
        with allure.step(f"Search photos: {params}"):
            return self.get("/search/photos", **params)

    def get_photo(self, photo_id):
        with allure.step(f"Get photo {photo_id}"):
            return self.get(f"/photos/{photo_id}")

    def random_photos(self, **params):
        with allure.step(f"Random photos: {params}"):
            return self.get("/photos/random", **params)

    def get_user(self, username):
        with allure.step(f"Get user {username}"):
            return self.get(f"/users/{username}")

    def user_photos(self, username, **params):
        with allure.step(f"Photos of user {username}"):
            return self.get(f"/users/{username}/photos", **params)

    def _hide_key(self, text):
        return text.replace(self.access_key, "***") if self.access_key else text

    def _report(self, response):
        line = self._hide_key(f"GET {response.request.url} -> {response.status_code}")
        log.info(line)
        allure.attach(line, name="Request", attachment_type=allure.attachment_type.TEXT)
        try:
            body = json.dumps(response.json(), indent=2, ensure_ascii=False)
        except ValueError:
            body = response.text
        allure.attach(
            self._hide_key(body),
            name=f"Response {response.status_code}",
            attachment_type=allure.attachment_type.JSON,
        )


def errors(response):
    """Unsplash returns errors as {"errors": ["..."]}."""
    try:
        return response.json().get("errors", [])
    except (ValueError, AttributeError):
        return []


def rate_limit(response):
    """(limit, remaining) from the X-Ratelimit-* headers, or None."""
    limit = response.headers.get("X-Ratelimit-Limit")
    remaining = response.headers.get("X-Ratelimit-Remaining")
    if limit is None or remaining is None:
        return None
    return int(limit), int(remaining)
