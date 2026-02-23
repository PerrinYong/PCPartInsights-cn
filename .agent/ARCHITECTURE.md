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
  -> (next) identity mapping + review queue + prices/reporting
```

## Module Responsibilities

- `buildcores-open-db-cn/`: product facts source layers and index builder.
- `data_pipeline/`: offline ingestion/build/publish jobs, including release switching.
- `PCCorner/backend/`: FastAPI runtime service (health, parts, build APIs).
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
- Frontend pages:
  - `/`, `/builder`, `/pick/[category]`, `/build/[id]`, `/build/[id]/prices`, policy/contact.

## Gaps To Close Before Full Production

- Build storage persistence is missing (memory-only service state).
- Compatibility and price services are placeholders, not business-complete.
- Market data has ingest and normalization, but no production-grade mapping/report loop yet.

## References

- `README.md`
- `docs/07-current-architecture-and-dataflow.md`
- `PCCorner/backend/README.md`
- `PCCorner/frontend/README.md`
