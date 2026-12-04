# Observations

Things I noticed about the Unsplash API while testing: differences from the documentation,
unexpected behaviour, possible bugs.

| # | Date | Request | Expected | Actual | Severity | Status |
|---|---|---|---|---|---|---|
| 1 | 2026-12-03 | GET /photos/random?count=31 (also 50 and 100) | 400 (the documented maximum is 30), or at least documented cutting to 30 | 200 and exactly 30 photos for 31, 50 and 100. The API silently cuts count to 30: no error and no warning header, so the client cannot tell it got fewer photos than it asked for | Minor | Confirmed |
| 2 | 2026-11-25 | GET /search/photos?order_by=latest | Photos sorted by created_at, newest first | Order does not match created_at | Minor | Investigating |
| 3 | 2026-11-25 | GET /search/photos?query=ubuwojmwfnqgwxxkohev (random 20 letters) | 0 results | 10 photos found; earlier zz9894413f4bfb42c9bb9710c4180c678e found 3. Search always finds something, looks like fuzzy or semantic search | Info | Expected behaviour |
| 4 | 2026-11-25 | Two identical requests | X-Ratelimit-Remaining goes down | Stays at 49, still 49 after ~30 requests. Looks like identical requests are cached and do not count against the limit | Info | Open |
| 5 | 2026-11-26 | The same request repeated after the hourly limit is used up | 403, like any other request | The repeated request still passes, new requests get 403 | Info | Open |
| 6 | 2026-11-26 | any request after the hourly limit is used up | 429 Too Many Requests (common standard for rate limits) | 403 Forbidden with text "Rate Limit Exceeded" | Info | Handled in client |
| 7 | 2026-12-04 | GET /search/photos?query=street&order_by=oldest | 400, like for a wrong orientation or color | 200 and 10 photos, the unknown value is silently ignored. Wrong orientation and color return 400 ("orientation does not have a valid value", "color does not have a valid value"), so parameter checks are inconsistent | Minor | Confirmed |
| 8 | 2026-12-04 | GET /search/photos?query=street with page=0, page=-1, per_page=0, per_page=-5 | 400 for page and per_page below 1 | page and per_page are not validated: page=0 and page=-1 return 200 and 10 photos; per_page=0 returns 10 photos (the default), per_page=-5 returns 1 photo, so 0 and negative numbers are handled differently | Minor | Confirmed |
