"""Checks of helpers and response models. No network."""

import copy

import allure
import pytest
from pydantic import ValidationError

from api.models import Photo
from tests.helpers import (
    STREET_QUERIES,
    exposure_seconds,
    is_grayish,
    random_invalid_value,
    random_query,
)

pytestmark = allure.feature("Helpers and models (mock)")

PHOTO = {
    "id": "abc123",
    "created_at": "2024-05-01T10:00:00Z",
    "width": 4000,
    "height": 6000,
    "color": "#262626",
    "likes": 12,
    "urls": {
        size: f"https://images.unsplash.com/photo-1?w={w}"
        for size, w in [("raw", 0), ("full", 0), ("regular", 1080), ("small", 400), ("thumb", 200)]
    },
    "user": {"id": "u1", "username": "street_shooter", "name": "Street Shooter"},
}


@pytest.mark.parametrize(
    ("color", "gray"),
    [
        ("#262626", True),
        ("#d9d9d9", True),
        ("#0c0c0c", True),
        ("#40403a", True),
        ("#a67356", False),
        ("#2659a6", False),
        ("#26a640", False),
    ],
)
@allure.title("is_grayish({color}) is {gray}")
def test_is_grayish(color, gray):
    assert is_grayish(color) is gray


@pytest.mark.parametrize(
    ("value", "seconds"), [("1/250", 0.004), ("1/8000", 0.000125), ("0.5", 0.5), ("30", 30)]
)
@allure.title("Exposure '{value}' is {seconds} s")
def test_exposure_seconds(value, seconds):
    assert exposure_seconds(value) == pytest.approx(seconds)


@allure.title("Random query is always a street photography word")
def test_random_query():
    assert all(random_query() in STREET_QUERIES for _ in range(20))


@allure.title("Valid photo is accepted, extra fields are ignored")
def test_valid_photo():
    data = copy.deepcopy(PHOTO)
    data["new_field"] = "something new"

    assert Photo.model_validate(data).user.username == "street_shooter"


def broken(field, value):
    data = copy.deepcopy(PHOTO)
    if value is None:
        del data[field]
    else:
        data[field] = value
    return data


@pytest.mark.parametrize(
    ("case", "data"),
    [
        ("color is not hex", broken("color", "gray")),
        ("negative likes", broken("likes", -1)),
        ("zero width", broken("width", 0)),
        ("user is missing", broken("user", None)),
        ("image link is not a URL", broken("urls", {**PHOTO["urls"], "small": "not a link"})),
        ("date is not a date", broken("created_at", "yesterday")),
    ],
)
@allure.title("Broken photo is rejected: {case}")
def test_broken_photo(case, data):
    with pytest.raises(ValidationError):
        Photo.model_validate(data)


@allure.title("random_invalid_value returns letters that are not an allowed value")
def test_random_invalid_value():
    valid = ["landscape", "portrait", "squarish"]
    for _ in range(20):
        value = random_invalid_value(valid)
        assert value not in valid
        assert value.isalpha() and value.islower() and len(value) == 8
