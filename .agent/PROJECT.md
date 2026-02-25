# Project Charter

## Identity

- Project ID: `pcpartinsights-cn`
- Product Name: `PCCorner`
- Repository: `PerrinYong/PCPartInsights-cn`

## Objective

Deliver a China-first PC build decision platform powered by offline data pipelines and read-only runtime snapshots:

1. Stable product facts from OpenDB upstream + CN incremental layer.
2. Continuous market ingest from compliant sources (currently JD Union).
3. Web product (backend + frontend) that exposes builder, part picker, and pricing workflow skeleton.
4. Progressive evolution to full market alignment, pricing intelligence, and deploy-ready operations.

## Current Product Scope

### Implemented now

- Backend runtime API in `PCCorner/backend` (health, parts, build CRUD, compatibility/prices skeleton).
- Market artifact API in backend (`/api/v1/market/*`) for mapping/review/daily report reads.
- Frontend runtime pages in `PCCorner/frontend` (`/`, `/builder`, `/pick/[category]`, `/build/[id]`, `/build/[id]/prices`, policy/contact pages).
- Offline publish pipeline in `data_pipeline/jobs/run_daily_pipeline.py` generating release snapshots and atomically switching `CURRENT`.
- JD Union source integration with ingest+normalize (`sources/jd_union/*`, `data_pipeline/jobs/run_market_ingest.py`).
- M1 minimum closed loop job (`data_pipeline/jobs/run_market_loop.py`) generating mapping/review/report/promotion artifacts.
- Product feedback writeback job (`data_pipeline/jobs/update_product_facts_from_market.py`) that can promote screened market candidates into `buildcores-open-db-cn/open-db-cn/` and generate audit report.
- Linux deployment scripts in `deploy/` for bootstrap + deploy + systemd timer wiring.

### Not complete yet

- Persistent build storage (currently in-memory only).
- Real compatibility rule engine (current endpoint returns empty issues + placeholder wattage).
- Real merchant price aggregation in runtime API.
- Market mapping precision/recall and promotion quality gates still need production hardening.
- Daily report quality still limited by broad mixed-category JD pools.

## Constraints

- Compliance-first source strategy (official/authorized APIs first).
- Product facts and market facts remain semantically isolated.
- Runtime app must not trigger live ingest in request path.
- All conclusion-level outputs must remain traceable to source snapshot and rule version.

## Quality Bar

- Any behavior change requires local deterministic verification path.
- `.agent` state must track real execution step and checkpoint.
- Plan/status updates are step/checkpoint based, not date-estimate based.

## Canonical Docs

- `docs/文档导航.md`
- `docs/产品定位与商业认知（完整版）.md`
- `docs/系统框架实现方案（完整版）.md`
- `docs/工程架构与数据流程（完整版）.md`
- `docs/研发主计划.md`
- `docs/当前研发路线与进度.md`
