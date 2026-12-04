import math
import string

import allure
import pytest

from api.client import errors
from api.models import SearchResult
from tests.helpers import (
    SQUARISH_MAX_RATIO,
    SQUARISH_MIN_RATIO,
    aspect_ratio,
    is_grayish,
    random_invalid_value,
    random_query,
    rnd,
)

pytestmark = allure.feature("Search photos")

# Allowed values from the Unsplash docs for GET /search/photos
ORIENTATIONS = ["landscape", "portrait", "squarish"]
COLORS = [
    "black_and_white", "black", "white", "yellow", "orange", "red",
    "purple", "magenta", "green", "teal", "blue",
]  # fmt: skip
ORDER_BY = ["relevant", "latest"]

# Wrong values are random letters picked before the run, so they repeat with the same TEST_SEED
INVALID_ORIENTATION = random_invalid_value(ORIENTATIONS)
INVALID_COLOR = random_invalid_value(COLORS)
INVALID_ORDER_BY = random_invalid_value(ORDER_BY)


@allure.title("Search for street photos returns valid results")
def test_search_street_photos(api):
    query = random_query()
    allure.dynamic.parameter("query", query)

    response = api.search_photos(query, per_page=10)

    assert response.status_code == 200
    result = SearchResult.model_validate(response.json())
    assert result.total > 0, f"nothing found for '{query}'"
    assert len(result.results) == 10
    assert result.total_pages == math.ceil(result.total / 10)


@pytest.mark.parametrize("per_page", [1, 30])
@allure.title("per_page={per_page} returns exactly {per_page} photos")
def test_per_page_boundaries(api, per_page):
    response = api.search_photos("street", per_page=per_page)

    assert response.status_code == 200
    assert len(SearchResult.model_validate(response.json()).results) == per_page


@allure.title("per_page above the maximum (31) returns no more than 30 photos")
def test_per_page_above_max(api):
    response = api.search_photos("street", per_page=31)

    assert response.status_code == 200
    assert len(SearchResult.model_validate(response.json()).results) <= 30


@allure.title("Orientation filter: landscape photos are wider than tall")
def test_landscape_filter(api):
    result = SearchResult.model_validate(api.search_photos(random_query(), orientation="landscape").json())

    assert result.results
    for photo in result.results:
        assert photo.width > photo.height, f"{photo.id} is {photo.width}x{photo.height}"


@allure.title("Orientation filter: portrait photos are taller than wide")
def test_portrait_filter(api):
    result = SearchResult.model_validate(api.search_photos(random_query(), orientation="portrait").json())

    assert result.results
    for photo in result.results:
        assert photo.height > photo.width, f"{photo.id} is {photo.width}x{photo.height}"


@allure.title("Orientation filter: squarish photos are close to 1:1")
def test_squarish_filter(api):
    result = SearchResult.model_validate(api.search_photos(random_query(), orientation="squarish").json())

    assert result.results
    for photo in result.results:
        assert SQUARISH_MIN_RATIO <= aspect_ratio(photo) <= SQUARISH_MAX_RATIO, (
            f"{photo.id} is {photo.width}x{photo.height}"
        )


@allure.title("Color filter black_and_white: main color of every photo is gray")
def test_black_and_white_filter(api):
    result = SearchResult.model_validate(api.search_photos(random_query(), color="black_and_white").json())

    assert result.results
    not_gray = [f"{p.id} ({p.color})" for p in result.results if not is_grayish(p.color)]
    assert not not_gray, f"photos with a colored main color: {not_gray}"


@allure.title("Pages 1 and 2 have different photos")
def test_pages_do_not_repeat(api):
    query = random_query()
    page1 = SearchResult.model_validate(api.search_photos(query, page=1, per_page=10).json())
    page2 = SearchResult.model_validate(api.search_photos(query, page=2, per_page=10).json())

    ids1 = {p.id for p in page1.results}
    ids2 = {p.id for p in page2.results}
    assert not ids1 & ids2, f"repeated photos: {ids1 & ids2}"


@pytest.mark.xfail(reason="OBSERVATIONS.md #2: order_by=latest is not sorted by created_at", strict=False)
@allure.title("order_by=latest: newest photos come first")
def test_order_by_latest(api):
    result = SearchResult.model_validate(api.search_photos("street", order_by="latest").json())

    dates = [p.created_at for p in result.results]
    assert dates == sorted(dates, reverse=True)


# Unsplash search is fuzzy and finds photos even for random letters, so total == 0
# cannot be checked. See OBSERVATIONS.md #3.
@allure.title("Random letters find far fewer photos than a real query")
def test_nonsense_query_finds_less_than_real_query(api):
    word = "".join(rnd.choices(string.ascii_lowercase, k=20))
    allure.dynamic.parameter("word", word)

    nonsense_response = api.search_photos(word)
    real_response = api.search_photos("street photography")

    assert nonsense_response.status_code == 200
    assert real_response.status_code == 200
    nonsense = SearchResult.model_validate(nonsense_response.json())
    real = SearchResult.model_validate(real_response.json())
    assert nonsense.total < real.total * 0.01, (
        f"'{word}' found {nonsense.total} photos, 'street photography' found {real.total}"
    )


@pytest.mark.parametrize("query", [None, ""], ids=["no query", "empty query"])
@allure.title("Search without a query returns 400")
def test_search_without_query(api, query):
    response = api.search_photos(query)

    assert response.status_code == 400
    assert errors(response), "error text is missing"


@pytest.mark.parametrize(
    "param, value",
    [("orientation", INVALID_ORIENTATION), ("color", INVALID_COLOR)],
    ids=["orientation", "color"],
)
@allure.title("Unknown {param} value '{value}' returns 400 that names the parameter")
def test_invalid_filter_value(api, param, value):
    response = api.search_photos("street", **{param: value})

    assert response.status_code == 400
    assert any(param in error for error in errors(response)), f"errors: {errors(response)}"


# order_by is not validated, unlike orientation and color. See OBSERVATIONS.md #7.
@allure.title("Unknown order_by value '{value}' is ignored and photos are returned")
@pytest.mark.parametrize("value", [INVALID_ORDER_BY], ids=["random"])
def test_invalid_order_by_is_ignored(api, value):
    response = api.search_photos("street", order_by=value)

    assert response.status_code == 200
    assert SearchResult.model_validate(response.json()).results


# page is not validated. See OBSERVATIONS.md #8.
@allure.title("page=0 is accepted and photos are returned")
def test_page_zero(api):
    response = api.search_photos("street", page=0)

    assert response.status_code == 200
    assert SearchResult.model_validate(response.json()).results


# per_page is not validated: 0 gives the default 10 photos, a negative value gives 1. See OBSERVATIONS.md #8.
@pytest.mark.parametrize("per_page, expected", [(0, 10), (-5, 1)], ids=["zero", "negative"])
@allure.title("per_page={per_page} is accepted and returns {expected} photos")
def test_per_page_not_positive(api, per_page, expected):
    response = api.search_photos("street", per_page=per_page)

    assert response.status_code == 200
    assert len(SearchResult.model_validate(response.json()).results) == expected
