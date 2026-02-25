# PCCorner Backend (FastAPI)

Backend service for StoneHeart's PCCorner (`pcfacts.cn`).

## Run (dev)

```bash
cd PCCorner/backend
python -m venv .venv
.venv\Scripts\activate
pip install -e .
uvicorn app.main:app --reload --port 8080
```

## Environment

- `PCFACTS_ENV` default: `dev`
- `PCFACTS_DATA_ROOT` default: `../../var/pcfacts`
- Runtime product DB is resolved from:
  - `var/pcfacts/CURRENT`
  - `var/pcfacts/releases/<release_id>/product_facts.sqlite`

JD Union ingest requires:

- `JD_UNION_APP_KEY`
- `JD_UNION_APP_SECRET`
- `JD_UNION_ACCESS_TOKEN` (only for auth-required APIs)

Note: JD ingest is designed to run in offline pipeline jobs, not app request path.

## Current API (MVP)

- `GET /health`
- `GET /api/v1/parts`
- `GET /api/v1/parts/{product_id}`
- `POST /api/v1/builds`
- `GET /api/v1/builds/{build_id}`
- `POST /api/v1/builds/{build_id}/items`
- `GET /api/v1/builds/{build_id}/compatibility`
- `GET /api/v1/builds/{build_id}/prices`
- `GET /api/v1/market/mapping?day=YYYYMMDD`
- `GET /api/v1/market/review-queue?day=YYYYMMDD`
- `GET /api/v1/market/daily-report?day=YYYYMMDD`
