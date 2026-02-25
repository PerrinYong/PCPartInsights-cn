# Memory Index

Store only high-signal memory for cross-session continuity.

## Entry format

- ID: `M-0001`
- Type: `decision|bugfix|discovery|risk|rule`
- Summary: short actionable statement
- Affects: modules/domains impacted
- References: file paths

## Entries

- ID: `M-0001`
  - Type: `decision`
  - Summary: "Use strict three-layer boundary: product facts != market facts != industry context"
  - Affects: `product_facts`, `market_facts`, `industry_context`, `reporting`
  - References: `docs/02-optimized-framework.md`, `.agent/DECISIONS.md`

- ID: `M-0002`
  - Type: `discovery`
  - Summary: "M0 is complete: product index build and viewer are already operational on OpenDB fork"
  - Affects: `buildcores-open-db-cn`, `product_facts`, `README`
  - References: `M0-COMPLETION-SUMMARY.md`, `README.md`

- ID: `M-0003`
  - Type: `rule`
  - Summary: "Planning/execution must use cycle+step checkpoints, never calendar dates"
  - Affects: `.agent/PLAN.yaml`, `.agent/STATE.yaml`, `.agent/HANDOFF.md`
  - References: `.agent/AGENT_QUICKSTART.md`

- ID: `M-0004`
  - Type: `risk`
  - Summary: "Low-confidence mapping can poison trend analysis; unresolved mappings must stay out of mainline metrics"
  - Affects: `market_facts`, `reports`, `contracts`
  - References: `docs/03-execution-plan.md`, `.agent/ARCHITECTURE.md`

- ID: `M-0005`
  - Type: `discovery`
  - Summary: "PCCorner is deployable as online MVP: backend/frontend/deploy scripts exist, but compatibility/prices and mapping-report loop are still skeleton/incomplete"
  - Affects: `PCCorner/backend`, `PCCorner/frontend`, `deploy`, `data_pipeline`, `docs`
  - References: `PCCorner/backend/app/api/v1/builds.py`, `PCCorner/frontend/app/build/[id]/prices/page.tsx`, `deploy/pccorner_deploy.sh`

- ID: `M-0006`
  - Type: `rule`
  - Summary: "Use a single one-click wrapper as operator entrypoint while retaining bootstrap/deploy scripts for composability"
  - Affects: `deploy`, `README`, `.agent/PLAN.yaml`
  - References: `deploy/pccorner_bootstrap.sh`, `deploy/pccorner_deploy.sh`

- ID: `M-0007`
  - Type: `discovery`
  - Summary: "M1 minimum market loop is executable end-to-end (ingest -> mapping/review/report -> promotion candidates)."
  - Affects: `data_pipeline/jobs/run_market_loop.py`, `market_facts/*`, backend market APIs
  - References: `data_pipeline/jobs/run_market_loop.py`, `PCCorner/backend/app/api/v1/market.py`, `docs/09-jd-union-m1-implementation.md`

- ID: `M-0008`
  - Type: `rule`
  - Summary: "Market-to-product writeback must require valid channel_sku and category guardrails before writing open-db-cn JSON."
  - Affects: `data_pipeline/jobs/update_product_facts_from_market.py`, `buildcores-open-db-cn/open-db-cn/`
  - References: `data_pipeline/jobs/update_product_facts_from_market.py`, `docs/09-jd-union-m1-implementation.md`

- ID: `M-0009`
  - Type: `risk`
  - Summary: "Mixed-category jingfen pools can over-generate false promotion candidates; mapping/promotion thresholds must remain conservative."
  - Affects: `sources/jd_union/ingest.py`, `data_pipeline/jobs/run_market_loop.py`, reports
  - References: `market_facts/reports/20260226/daily_report.json`, `var/pcfacts/releases/20260226_005328/market_facts/reports/20260226/product_facts_feedback_report.json`
