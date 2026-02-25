# data_pipeline

Offline data pipeline for daily updates.

Design goal:

- Collection and processing are fully asynchronous from app runtime.
- App reads prebuilt snapshots only.

## Jobs

- `jobs/run_daily_pipeline.py`
  - sync product source (submodule pointer)
  - rebuild product index json
  - build product SQLite snapshot
  - optional JD market ingest to raw/normalized
  - run M1 minimum market loop (mapping/review_queue/daily_report)
  - write release manifest and switch CURRENT pointer
  - optional app restart hook

- `jobs/run_market_loop.py`
  - read normalized market snapshots
  - resolve listing -> product_id mappings with confidence
  - route low-confidence or unmapped records to review queue
  - generate deterministic daily machine report
  - output promotion candidates for product-facts feedback

## Runtime data root

Default: `var/pcfacts/`

- `var/pcfacts/releases/<release_id>/product_facts.sqlite`
- `var/pcfacts/releases/<release_id>/manifest.json`
- `var/pcfacts/CURRENT`
