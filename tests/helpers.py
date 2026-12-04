"""Helpers for photo checks and test data.

Test data is picked at random right before each run: a street-photography search word and a photo from
the results. So every run checks other photos. The seed is shown in the pytest header,
TEST_SEED=<seed> repeats the same choice.
"""

import os
import random
import string
import time

SEED = int(os.getenv("TEST_SEED") or time.time_ns() % 1_000_000)
rnd = random.Random(SEED)

STREET_QUERIES = [
    "street photography",
    "street",
    "city street",
    "crosswalk",
    "subway",
    "night city",
    "rainy street",
    "street market",
    "pedestrians",
    "alley",
    "tram",
    "urban",
]


def random_query():
    return rnd.choice(STREET_QUERIES)


def random_item(items):
    return rnd.choice(items)


def random_invalid_value(valid_values, length=8):
    """Random lowercase letters that are not one of `valid_values`, for negative tests."""
    while True:
        value = "".join(rnd.choices(string.ascii_lowercase, k=length))
        if value not in valid_values:
            return value


def random_items(items, count):
    """Up to `count` different random items."""
    return rnd.sample(items, min(count, len(items)))


def has_camera_data(photo):
    exif = photo.exif
    return exif is not None and any([exif.iso, exif.aperture, exif.exposure_time, exif.focal_length])


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


# Tolerances for checking search filters. Unsplash does not document how it decides that a photo is
# "black_and_white" or "squarish", so these numbers are not from the docs: they were picked by looking at
# real API responses. If the API starts returning photos outside them, the numbers may need adjusting.

# Max difference between the red, green and blue values of a photo's main color (`color` field) for it
# to count as gray. Black-and-white results have colors like #262626 or #d9d9d9, sometimes slightly tinted.
GRAY_TOLERANCE = 30

# Width/height range of photos returned by orientation=squarish (about 3:4 to 4:3).
SQUARISH_MIN_RATIO = 0.75
SQUARISH_MAX_RATIO = 1.33


def is_grayish(color, tolerance=GRAY_TOLERANCE):
    """A gray color has almost the same red, green and blue values."""
    r, g, b = hex_to_rgb(color)
    return max(r, g, b) - min(r, g, b) <= tolerance


def aspect_ratio(photo):
    return photo.width / photo.height


def exposure_seconds(value):
    """'1/250' -> 0.004, '0.5' -> 0.5, '30' -> 30.0"""
    if "/" in value:
        top, bottom = value.split("/")
        return float(top) / float(bottom)
    return float(value)
