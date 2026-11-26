# Street Photo API Tests

![tests](https://github.com/iuliiazhur/street-photo-api-tests/actions/workflows/tests.yml/badge.svg)

API tests for [Unsplash](https://unsplash.com/developers), a photo platform, using street photography as the theme.

The idea: not only check that the API answers 200, but check that the **photo data makes sense**.
If I ask for portrait photos, they must be taller than wide. If I ask for black and white photos,
their main color must be gray. Camera settings must be realistic.

📊 Test report: https://iuliiazhur.github.io/street-photo-api-tests/

## What is checked

| Area | Checks |
|---|---|
| Search | results and pages, `per_page` boundaries (1, 30, 31), no repeated photos between pages, sorting by date, empty query, word that finds nothing |
| Filters | `landscape` / `portrait` / `squarish` compared with the real width and height; `black_and_white` compared with the photo's main color |
| Photo details | same data as in search, camera data (ISO, aperture, shutter speed, focal length) in realistic ranges, valid coordinates, image links |
| Photographer | profile matches the photo author, all photos in the list belong to this photographer |
| Random photos | one photo vs list, `count` boundaries (5, 30, 31), orientation |
| Access | wrong key, no key, rate limit headers |
| Negative | unknown photo, unknown photographer, missing query, count above maximum |

Response structure is checked with Pydantic models ([api/models.py](api/models.py)).

**Test data** is chosen at random right before each run: a street-photography search word
(`crosswalk`, `subway`, `rainy street`, ...) and a photo from the results. So every run checks
different photos. The seed is printed at the start; `TEST_SEED=<seed> pytest` repeats the same run.

**Mock tests** check the test code itself without network: the client, helper functions and models.

## Stack

Python 3.12 · pytest · requests · Pydantic · responses (mocks) · Allure · Ruff · GitHub Actions

## Project structure

```
api/
  client.py        # requests to Unsplash, key is hidden in logs and reports
  models.py        # expected response structure
tests/
  helpers.py       # photo helpers and random test data
  live/            # real requests to api.unsplash.com
    test_search.py
    test_photo.py
    test_random.py
    test_access.py
  mock/            # no network
OBSERVATIONS.md    # things I noticed about the API
```

## How to run

1. Get a free key: https://unsplash.com/developers → New Application → Access Key.
2. Install and add the key:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # paste the key into .env
```

3. Run:

```bash
pytest              # all tests
pytest -m mock      # without network
pytest -m live      # real API
```

4. Report (needs [Allure](https://allurereport.org/docs/install/)): `allure serve allure-results`

**Note:** a new Unsplash app allows 50 requests per hour. One full run uses about 30,
so run the live tests not more than once an hour.

## CI

GitHub Actions runs lint, mock and live tests on every push and pull request (and on manual start), and publishes the Allure
report to GitHub Pages. The key is stored as the repository secret `UNSPLASH_ACCESS_KEY`.
