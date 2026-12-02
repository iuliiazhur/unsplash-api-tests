import allure
import pytest

from api.client import errors
from api.models import Photo, SearchResult, UserProfile
from tests.helpers import exposure_seconds, has_camera_data, random_items, random_query

pytestmark = allure.feature("Photo details")

MAX_TRIES = 3


@pytest.fixture(scope="module")
def picked_photo(api):
    """A random street photo from a search, as (search result, details).

    Up to MAX_TRIES random photos are tried and the first one with camera data is taken,
    so the EXIF test is skipped less often. If none has camera data, the last one is used.
    """
    query = random_query()
    result = SearchResult.model_validate(api.search_photos(query, per_page=30).json())
    assert result.results, f"nothing found for '{query}'"

    for photo in random_items(result.results, MAX_TRIES):
        response = api.get_photo(photo.id)
        assert response.status_code == 200
        details = Photo.model_validate(response.json())
        if has_camera_data(details):
            break
    return photo, details


@pytest.fixture(scope="module")
def street_photo(picked_photo):
    return picked_photo[0]


@pytest.fixture(scope="module")
def details(picked_photo):
    return picked_photo[1]


@allure.title("Photo details match the search result")
def test_details_match_search(street_photo, details):
    allure.dynamic.parameter("photo", street_photo.id)

    assert details.id == street_photo.id
    assert (details.width, details.height) == (street_photo.width, street_photo.height)
    assert details.color == street_photo.color
    assert details.user.username == street_photo.user.username


@allure.title("Camera data (EXIF) has realistic values")
def test_exif_values(details):
    if not has_camera_data(details):
        pytest.skip(f"photo {details.id} has no camera data")
    exif = details.exif

    if exif.iso:
        assert 25 <= exif.iso <= 409600, f"ISO {exif.iso}"
    if exif.aperture:
        assert 0.7 <= float(exif.aperture) <= 64, f"aperture f/{exif.aperture}"
    if exif.exposure_time:
        assert 0 < exposure_seconds(exif.exposure_time) <= 3600, f"exposure {exif.exposure_time}"
    if exif.focal_length:
        assert 1 <= float(exif.focal_length) <= 2000, f"focal length {exif.focal_length} mm"


@allure.title("Location coordinates are valid")
def test_location_coordinates(details):
    position = details.location.position if details.location else None
    if position is None or position.latitude is None or position.longitude is None:
        pytest.skip(f"photo {details.id} has no coordinates")

    assert -90 <= position.latitude <= 90
    assert -180 <= position.longitude <= 180


@allure.title("All image links point to images.unsplash.com over HTTPS")
def test_image_links(details):
    for size, url in details.urls.model_dump().items():
        assert url.scheme == "https", size
        assert url.host == "images.unsplash.com", f"{size}: {url}"


@allure.title("Photographer profile matches the photo author")
def test_photographer_profile(api, details):
    response = api.get_user(details.user.username)

    assert response.status_code == 200
    user = UserProfile.model_validate(response.json())
    assert user.username == details.user.username
    assert user.id == details.user.id
    assert user.total_photos >= 1, f"{user.username} is the author of {details.id} but has 0 photos"


@allure.title("All photos in the photographer's list belong to this photographer")
def test_photographer_photos(api, details):
    username = details.user.username

    response = api.user_photos(username, per_page=10)

    assert response.status_code == 200
    photos = [Photo.model_validate(p) for p in response.json()]
    assert photos, f"{username} has no photos"
    assert all(p.user.username == username for p in photos)


@allure.title("Unknown photo id returns 404")
def test_unknown_photo(api):
    response = api.get_photo("no-such-photo-123")

    assert response.status_code == 404
    assert errors(response)


@allure.title("Unknown photographer returns 404")
def test_unknown_user(api):
    response = api.get_user("no-such-user-zz-123456789")

    assert response.status_code == 404
