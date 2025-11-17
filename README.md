# test-crawl

Something to test crawling functions.

## Singapore Airlines redemption crawler

This repository now contains a small Playwright-based crawler that captures the lowest redemption mileage quotes exposed on the Singapore Airlines website. It:

- opens the redemption search page,
- optionally signs in with KrisFlyer credentials,
- fills a one-way or return search,
- listens for award-related JSON responses, and
- extracts the lowest mileage value per cabin.

### Setup

1. Install dependencies:

   ```bash
   pip install -r requirements.txt
   playwright install chromium
   ```

2. (Optional) export credentials if you need logged-in availability:

   ```bash
   export SQ_USERNAME="you@example.com"
   export SQ_PASSWORD="super-secret"
   ```

### Usage

Run the CLI directly with your search parameters:

```bash
python -m sqa_crawler SIN JFK 2024-12-01 --cabin BUSINESS \
  --username "$SQ_USERNAME" --password "$SQ_PASSWORD" --headful
```

Key flags:

- `--headful` opens the browser window so you can adjust selectors if the site changes.
- `--return-date` enables a return search.
- `--cabin` accepts `ECONOMY`, `PREMIUM_ECONOMY`, `BUSINESS`, or `FIRST`.

When the crawl succeeds, the tool prints the lowest miles per cabin that were found in the captured responses. If no results are returned, rerun with `--headful` to confirm that the selectors still match the live site.
