# Change: Integrate Opaque Stage Marker Gate into Fast Doc Checks

- **Date**: 2026-03-10
- **Owner**: Architecture Committee
- **Status**: Active
- **Type**: Governance hardening

---

## Context

Semantic stage naming is the canonical policy for enterprise cutover execution. Opaque `P*`
markers can re-enter planning surfaces when edits bypass strict stage semantics. The repository had
an existing checker (`check_opaque_stage_markers`) but it was not part of the fast doc-check path.

---

## Decision

1. Make `check_opaque_stage_markers` a mandatory step in `run_doc_checks_fast` via the doc-check
   plan.
1. Expand checker scope from a narrow file list to mixed file/directory targets, including the full
   `docs/ssot/planning/02` domain.
1. Keep enforcement deterministic: missing configured paths are treated as explicit violations.

---

## Expected Outcome

- Any reintroduction of opaque `P*` stage markers in active enterprise planning/control-plane docs
  fails fast in standard doc checks.
- Stage naming remains semantic and recoverable across human + multi-agent sessions.
- Governance drift is prevented earlier, before larger rollout batches.

---

## Impacted Modules

- `scripts/checks/check_opaque_stage_markers.py`
- `scripts/run/doc_checks_plan.py`
- `tests/unit/scripts/test_check_opaque_stage_markers.py`
- `tests/unit/scripts/test_doc_checks_plan_math_formulas.py`
