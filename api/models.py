"""Expected response structure. If a required field is missing or has a wrong type, validation fails.
Extra fields are ignored, so a new field in the API does not break the tests."""

from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl


class User(BaseModel):
    id: str
    username: str = Field(min_length=1)
    name: str


class UserProfile(BaseModel):
    """GET /users/:username"""

    id: str
    username: str = Field(min_length=1)
    name: str
    total_photos: int = Field(ge=0)


class Urls(BaseModel):
    raw: HttpUrl
    full: HttpUrl
    regular: HttpUrl
    small: HttpUrl
    thumb: HttpUrl


class Exif(BaseModel):
    make: str | None = None
    model: str | None = None
    exposure_time: str | None = None
    aperture: str | None = None
    focal_length: str | None = None
    iso: int | None = None


class Position(BaseModel):
    latitude: float | None = None
    longitude: float | None = None


class Location(BaseModel):
    city: str | None = None
    country: str | None = None
    position: Position | None = None


class Photo(BaseModel):
    id: str = Field(min_length=1)
    created_at: datetime
    width: int = Field(gt=0)
    height: int = Field(gt=0)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    description: str | None = None
    alt_description: str | None = None
    likes: int = Field(ge=0)
    urls: Urls
    user: User
    # only in the photo details (GET /photos/:id)
    exif: Exif | None = None
    location: Location | None = None


class SearchResult(BaseModel):
    total: int = Field(ge=0)
    total_pages: int = Field(ge=0)
    results: list[Photo]
