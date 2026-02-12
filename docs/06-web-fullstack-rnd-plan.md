# Web Fullstack RnD Plan (pcfacts.cn)

This document defines the execution plan for frontend/backend development of pcfacts.cn.

Scope is aligned with:

- `docs/00-PLAN.md`
- `buildcores-open-db-cn/open-db-upstream/open-db/`
- `buildcores-open-db-cn/open-db-cn/`
- JD Union integration (`sources/jd_union/`)

---

## 1. Product Direction

Target product is a China-first PC build decision platform:

- Product-facts driven builder
- Compatibility-first selection flow
- Merchant-aware price comparison
- JD Union compliant link generation

Reference patterns:

- PCPartPicker list/builder flow (row-based build table + choose flow)
- DIY888 trust/community patterns (CN user education and anti-scam cues)

---

## 2. IA and Core Pages

Required MVP pages:

1. `/` home
2. `/builder` build table and compatibility status
3. `/pick/[category]` part picker with filters
4. `/build/[id]` saved build detail
5. `/build/[id]/prices` prices-by-merchant
6. `/policy/privacy` and `/policy/terms`
7. `/about/contact`

---

## 3. Backend Architecture (FastAPI)

### 3.1 Service Boundaries

- `catalog`: product facts read/query
- `builder`: build session CRUD and cost rollup
- `compatibility`: rule check entry point
- `market`: quote aggregation and merchant view
- `affiliate`: JD union link generation boundary

### 3.2 Initial API Surface

- `GET /health`
- `GET /api/v1/parts?category=&q=&page=`
- `GET /api/v1/parts/{product_id}`
- `POST /api/v1/builds` (create build)
- `GET /api/v1/builds/{build_id}`
- `POST /api/v1/builds/{build_id}/items` (add/replace part)
- `GET /api/v1/builds/{build_id}/compatibility`
- `GET /api/v1/builds/{build_id}/prices`

Note:

- Ingest APIs are not in runtime request path. Data collection runs in offline pipeline jobs under `data_pipeline/`.

### 3.3 Data Source Strategy

- Product facts primary source: `buildcores-open-db-cn/dist/product_facts/index.json`
- CN incremental truth: `buildcores-open-db-cn/open-db-cn/`
- Runtime caches: in-memory first (MVP), then Redis
- Persistent DB: PostgreSQL planned for next stage

---

## 4. Frontend Architecture (Next.js)

### 4.1 UI Principles

- Builder as primary working surface
- Fast add/replace part loop
- Clear compatibility signal at top of builder
- Price and merchant data visible without deep navigation

### 4.2 Initial Component Model

- `TopNav`
- `BuilderHeader` (build id + compatibility + estimated wattage)
- `BuildTable`
- `BuildRow`
- `PartPickerTable`
- `FilterSidebar`
- `PriceComparisonTable`

---

## 5. M0.1 Execution Breakdown (Detailed)

### M0.1-A Foundation

1. Stand up backend skeleton and API contracts.
2. Stand up frontend skeleton and page routing.
3. Hook frontend to backend mock/live API boundary.

Done when:

- Frontend pages render through real backend endpoints.
- Build create/add-part flow works end-to-end.

### M0.1-B Candidate Feedback Pipeline

1. Ingest JD Union listing payload snapshots.
2. Extract product candidates and evidence sets.
3. Match candidates against product facts index.
4. Route low-confidence records to review queue.

Done when:

- Candidate queue generated from at least one jd source route.
- Review queue is queryable by API.

### M0.1-C Promotion Safety Gates

1. Enforce multi-source and attribute-consistency checks.
2. Create promotion candidate set for `open-db-cn`.
3. Keep full audit trail (resolver version and evidence hash).

Done when:

- Promotion set can be generated deterministically.
- Unsafe records never enter primary product facts set.

---

## 6. Compliance and Operational Requirements

- Secrets (`JD_UNION_APP_KEY`, `JD_UNION_APP_SECRET`) never in repository
- Public pages required for platform onboarding:
  - privacy
  - terms
  - contact
- Request logging must redact tokens and signatures

---

## 7. Implementation Output in This Iteration

This iteration delivers:

- Optimized project structure with `apps/backend` and `apps/frontend`
- FastAPI initial service skeleton
- Next.js initial page skeleton
- Updated root docs and index references
