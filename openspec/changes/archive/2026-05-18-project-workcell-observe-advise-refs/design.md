# Design: Project Workcell Observe/Advise Refs

---

## Context

`apply_governance_runtime_adapter_result` already writes role-specific refs into outcome metadata:
`scanner.refs`, `advice.refs`, `proof.refs`, `evidence.refs`, `chronicle.refs`, and
`projection.refs`. It also merges every adapter ref into the evidence bundle. Workcell builders
consume the current merged evidence refs and state/advice booleans, but they discard the
role-specific scanner/advice refs.

That means the compact handoff surface knows state/advice ran, but it does not show where the state
snapshot or actionable advice artifact lives.

## Decisions

1. Project only `state_refs` and `advice_refs` in this slice because these are the observe/advise
   refs needed before reading detailed evidence.
1. Source the refs from `outcome.metadata`, not from filesystem paths or heuristic evidence-ref
   filtering.
1. Keep workcell and capsule payloads ref-only. They do not open local files or embed advice rows.
1. Preserve existing summary lines and append compact counts so existing substring-based consumers
   keep working.
1. Keep the field names role-oriented (`state_refs`, `advice_refs`) instead of adapter-name oriented
   (`scanner_refs`) because the consumer mental model is observe/advise.

## Boundaries

- No new IO is introduced in `di-effect-contracts`.
- Refs do not authorize provider execution or mutation.
- Missing adapters continue to produce empty lists and false state/advice semantics.
- The implementation remains current-runtime-safe and additive.

## Proof Plan

- Add focused assertions for local filesystem apply workcell refs.
- Add capsule projection assertions for the same refs and counts.
- Update summary assertions for compact ref counts.
- Run focused transition profile-flow tests, Ruff, mypy/ty for touched files, runtime-floor compatibility,
  OpenSpec validation, and strict push gates.
