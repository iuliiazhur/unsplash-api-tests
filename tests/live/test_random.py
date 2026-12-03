import allure
import pytest

from api.models import Photo
from tests.helpers import random_query

pytestmark = allure.feature("Random photos")


@allure.title("Random photo without count returns one photo object")
def test_one_random_photo(api):
    response = api.random_photos(query=random_query())

    assert response.status_code == 200
    assert isinstance(response.json(), dict)
    Photo.model_validate(response.json())


@allure.title("count=5 returns 5 different photos")
def test_five_random_photos(api):
    response = api.random_photos(query=random_query(), count=5)

    assert response.status_code == 200
    photos = [Photo.model_validate(p) for p in response.json()]
    assert len(photos) == 5
    assert len({p.id for p in photos}) == 5


@allure.title("Boundary: count=30 (maximum) returns 30 photos")
def test_max_count(api):
    response = api.random_photos(query="street", count=30)

    assert response.status_code == 200
    assert len(response.json()) == 30


@pytest.mark.parametrize("count", [31, 100], ids=["max+1", "far above max"])
@allure.title("Boundary: count={count} above the maximum is cut to 30 photos")
def test_count_above_max(api, count):
    # The docs say the maximum is 30. The API returns 200 instead of 400 and silently cuts the list
    # to 30 photos, see OBSERVATIONS.md #1
    response = api.random_photos(query="street", count=count)

    assert response.status_code == 200
    assert len(response.json()) == 30


@allure.title("Random portrait photos are taller than wide")
def test_random_portrait(api):
    response = api.random_photos(query=random_query(), orientation="portrait", count=5)

    assert response.status_code == 200
    for photo in [Photo.model_validate(p) for p in response.json()]:
        assert photo.height > photo.width, f"{photo.id} is {photo.width}x{photo.height}"
