# Architecture Summary

## Runtime + Pipeline Map

```text
OpenDB upstream + open-db-cn
  -> build_product_facts.py (json index)
  -> run_daily_pipeline.py
  -> releases/<release_id>/product_facts.sqlite + manifest.json
  -> CURRENT pointer switch
  -> PCCorner backend (readonly sqlite)
  -> PCCorner frontend (API consumer)

JD Union API
  -> run_market_ingest.py / run_daily_pipeline.py
  -> market_facts/raw + market_facts/normalized
  -> run_market_loop.py (mapping/review/report/promotion candidates)
  -> update_product_facts_from_market.py (guarded writeback to open-db-cn)
  -> release-scoped market_facts artifacts
```

## Module Responsibilities

- `buildcores-open-db-cn/`: product facts source layers and index builder.
- `data_pipeline/`: offline ingestion/build/publish jobs, including release switching.
- `data_pipeline/jobs/run_market_loop.py`: minimum market facts closed loop.
- `data_pipeline/jobs/update_product_facts_from_market.py`: market-to-product feedback writeback + audit report.
- `PCCorner/backend/`: FastAPI runtime service (health, parts, build APIs).
- `PCCorner/backend/app/api/v1/market.py`: market artifact read APIs.
- `PCCorner/frontend/`: Next.js user-facing product shell and builder flow.
- `deploy/`: Linux bootstrap, deploy, systemd units/timer, nginx config.
- `market_facts/`: raw + normalized market snapshot data output.

## Implemented Interfaces (verified)

- Backend:
  - `GET /health`
  - `GET /api/v1/parts`
  - `GET /api/v1/parts/{product_id}`
  - `POST /api/v1/builds`
  - `GET /api/v1/builds/{build_id}`
  - `POST /api/v1/builds/{build_id}/items`
  - `GET /api/v1/builds/{build_id}/compatibility` (skeleton)
  - `GET /api/v1/builds/{build_id}/prices` (skeleton)
  - `GET /api/v1/market/mapping?day=YYYYMMDD`
  - `GET /api/v1/market/review-queue?day=YYYYMMDD`
  - `GET /api/v1/market/daily-report?day=YYYYMMDD`
- Frontend pages:
  - `/`, `/builder`, `/pick/[category]`, `/build/[id]`, `/build/[id]/prices`, policy/contact.

## Gaps To Close Before Full Production

- Build storage persistence is missing (memory-only service state).
- Compatibility and price services are placeholders, not business-complete.
- M1 loop is executable but still needs production-grade precision/recall and promotion gating quality.

## References

- `README.md`
- `docs/07-current-architecture-and-dataflow.md`
- `PCCorner/backend/README.md`
- `PCCorner/frontend/README.md`
