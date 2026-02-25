# Agent Quickstart

## Goal

Start fast with minimal tokens and one executable target.

## Read order (strict)

1. `.agent/HANDOFF.md`
2. `.agent/PLAN.yaml`
3. `.agent/STATE.yaml`
4. `.agent/ARCHITECTURE.md`
5. `docs/05-current-positioning-and-progress.md`

## Execute rules

- Work only on the active step in `PLAN.yaml` (`doing`)
- Keep `PLAN.yaml` and `STATE.yaml` consistent
- Log major choices in `DECISIONS.md`
- Keep `MEMORY_INDEX.md` high-signal only
- Current known phase: `M0 completed`, `M0.1 delivered`, `M1 minimum loop implemented`, `M1 quality hardening in progress`

## No-time planning rule

- Do not plan by calendar date
- Advance by `cycle`, `step_id`, and `checkpoint`

## Human/Agent doc contract

- Canonical long-form docs are human-facing
- `.agent/` files are compact execution views
- Link to canonical docs instead of duplicating long text

## Session done checklist

1. Move completed acceptance items to done
2. Update blockers and next actions in `STATE.yaml`
3. Rewrite `HANDOFF.md` with exact next steps
