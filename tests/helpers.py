"""Helpers for photo checks and test data.

Test data is picked at random right before each run: a street-photography search word and a photo from
the results. So every run checks other photos. The seed is shown in the pytest header,
TEST_SEED=<seed> repeats the same choice.
"""

import os
import random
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


def random_items(items, count):
    """Up to `count` different random items."""
    return rnd.sample(items, min(count, len(items)))


def has_camera_data(photo):
    exif = photo.exif
    return exif is not None and any([exif.iso, exif.aperture, exif.exposure_time, exif.focal_length])


def hex_to_rgb(color):
    color = color.lstrip("#")
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


def is_grayish(color, tolerance=30):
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
