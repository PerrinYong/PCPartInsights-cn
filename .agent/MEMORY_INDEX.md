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
