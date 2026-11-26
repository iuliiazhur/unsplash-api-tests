# Observations

Things I noticed about the Unsplash API while testing: differences from the documentation,
unexpected behaviour, possible bugs.

| # | Date | Request | Expected | Actual | Severity | Status |
|---|---|---|---|---|---|---|
| 1 | 2026-11-25 | GET /photos/random?count=31 | 400 (the documented maximum is 30) | 200 | Minor | Open |
| 2 | 2026-11-25 | GET /search/photos?order_by=latest | Photos sorted by created_at, newest first | Order does not match created_at | Minor | Investigating |
| 3 | 2026-11-25 | GET /search/photos?query=ubuwojmwfnqgwxxkohev (random 20 letters) | 0 results | 10 photos found; earlier zz9894413f4bfb42c9bb9710c4180c678e found 3. Search always finds something, looks like fuzzy or semantic search | Info | Expected behaviour |
| 4 | 2026-11-25 | Two identical requests | X-Ratelimit-Remaining goes down | Stays at 49, still 49 after ~30 requests, looks like caching. Repeated requests with the same query still pass after the limit is used up, new queries get 403 (confirmed 2026-11-26). | Info | Open |
| 5 | 2026-11-26 | any request after the hourly limit is used up | 429 Too Many Requests (common standard for rate limits) | 403 Forbidden with text "Rate Limit Exceeded" | Info | Handled in client |

<!--
Example of one entry:

## 1. Black and white filter returns a photo with a colored main color

- **Request:** GET /search/photos?query=street&color=black_and_white
- **Expected:** every photo is black and white, so its main color is gray
- **Actual:** photo `<id>` has main color `#a67356` (brown)
- **Severity:** minor
- **How found:** test_black_and_white_filter, seed 123456
-->
