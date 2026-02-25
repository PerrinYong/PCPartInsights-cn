# Decisions (ADR-lite)

## D-0001

- Status: accepted
- Context: Product and market layers have very different noise profiles.
- Decision: Enforce strict three-layer separation (product facts, market facts, industry context).
- Consequences:
  - Pros: prevents cross-layer data pollution and keeps product IDs stable
  - Cons: requires explicit mapping and review queue workflows

## D-0002

- Status: accepted
- Context: Market data source durability and legal risk vary by channel.
- Decision: Use compliance-first ingestion strategy (official APIs/authorized channels first).
- Consequences:
  - Pros: sustainable operation and clearer data provenance
  - Cons: early market coverage may be narrower than full-web scraping

## D-0003

- Status: accepted
- Context: Low-confidence alignment can corrupt downstream trend and report outputs.
- Decision: `listing -> product_id` mapping must carry confidence+evidence and unresolved cases must enter `review_queue`.
- Consequences:
  - Pros: protects core analytics quality and supports auditable corrections
  - Cons: requires review workflow and governance overhead

## D-0004

- Status: accepted
- Context: Initial repo state had template `.agent` files not aligned to actual project phase.
- Decision: Align `.agent` files to real project state (`M0 complete`, `M1 kickoff`) and maintain cycle/step-based execution.
- Consequences:
  - Pros: improves continuity across sessions and reduces startup ambiguity
  - Cons: requires ongoing discipline to keep plan/state/handoff synchronized

## D-0005

- Status: accepted
- Context: Runtime service is intended for online availability, but market/compatibility/pricing capabilities are at different maturity levels.
- Decision: Treat deployment readiness as "online MVP" (service deployable with core part browse/build skeleton) and track advanced capabilities as explicit follow-up checkpoints.
- Consequences:
  - Pros: deployment and feature maturity are separated clearly, reducing ambiguous status reporting
  - Cons: requires strict communication to avoid over-claiming feature completeness

## D-0006

- Status: accepted
- Context: Existing deploy flow is split across bootstrap and deploy scripts; operators need a single stable entrypoint.
- Decision: Provide one wrapper script that orchestrates bootstrap (optional) + deploy + health checks with safe defaults.
- Consequences:
  - Pros: simpler operations handoff and fewer command errors
  - Cons: wrapper must preserve existing script compatibility and environment assumptions

## D-0007

- Status: accepted
- Context: M1 market artifacts were initially written at repo-level only, which made release audit paths less deterministic.
- Decision: Write market artifacts under release-scoped path when daily pipeline runs, and let backend read from CURRENT release first.
- Consequences:
  - Pros: release-level reproducibility and easier rollback/audit
  - Cons: tooling must handle fallback for older repo-level artifacts

## D-0008

- Status: accepted
- Context: Early promotion feedback runs produced false-positive product inserts from mixed-category traffic.
- Decision: Promotion writeback requires `channel_sku` presence, category guardrail pass, and schema-file existence check before writing `open-db-cn`.
- Consequences:
  - Pros: lower risk of polluting product facts and clearer audit trail
  - Cons: short-term candidate promotion volume decreases until mapping quality improves

## Template

Use this format for new records:

```text
## D-XXXX
- Status: proposed|accepted|deprecated
- Context: ...
- Decision: ...
- Consequences: ...
```
