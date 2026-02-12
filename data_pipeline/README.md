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
  - write release manifest and switch CURRENT pointer
  - optional app restart hook

## Runtime data root

Default: `var/pcfacts/`

- `var/pcfacts/releases/<release_id>/product_facts.sqlite`
- `var/pcfacts/releases/<release_id>/manifest.json`
- `var/pcfacts/CURRENT`
