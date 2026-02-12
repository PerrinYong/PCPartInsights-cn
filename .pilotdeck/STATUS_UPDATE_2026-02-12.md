# PilotDeck Status Update - 2026-02-12

## Summary

Updated local PilotDeck tracking to reflect the architecture transition to offline daily pipeline + readonly snapshot serving.

## Key Updates

1. Project progress updated to **55%**.
2. Current milestone moved to **M0.1 in progress**.
3. Runtime ingest API path removed; ingest moved to offline jobs.
4. Product serving switched from JSON full-load to SQLite snapshot query.
5. README expanded with non-technical operations daily runbook.

## Architecture Delta

- Before:
  - App runtime could trigger ingest.
  - Product catalog loaded index.json into memory.
  - Ops instructions were fragmented.

- After:
  - Ingest runs from `data_pipeline/jobs/` only.
  - App reads release snapshots via `var/pcfacts/CURRENT`.
  - Product queries are served from `product_facts.sqlite`.
  - Daily operations documented step-by-step for non-technical operators.

## Files Recorded

- `pilotdeck/status.yaml`
- `README.md`
- `docs/07-current-architecture-and-dataflow.md`
- `data_pipeline/jobs/run_daily_pipeline.py`
- `data_pipeline/jobs/run_market_ingest.py`
- `data_pipeline/jobs/build_product_facts_sqlite.py`
- `apps/backend/app/services/product_catalog_service.py`

## Sync Status

Remote PilotDeck API sync is still blocked due to missing credentials in `pilotdeck/status.yaml`:

- `project_id`
- `agent_id`
- `api_token`

Local logs and status are fully updated and ready for API sync when credentials are available.
