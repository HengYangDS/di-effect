# Design

## Decision

Extend the existing hook timing parser rather than adding a new evidence type. The evidence stream
already records enough facts:

- `budget_violations` names the exceeded stage, for example `policy_full=183.41s > budget=150.00s`.
- `stage_seconds` records whether a subsequent hook invocation executed that stage.

Closure therefore belongs in `hook_timing_unresolved_budget_overrun_detail(...)`: a subsequent
non-overrun row closes the previous residual only if it carries positive `stage_seconds` for each
violated stage. When no stage can be parsed from the overrun row, keep the previous conservative
fallback and allow a subsequent non-overrun row to close it.

## Reuse

- Reuse the existing JSONL append-only hook timing stream.
- Reuse the existing bounded `skill-scan` evidence reader.
- Reuse the existing quality-gate skill ownership and proof suite.

## Tradeoffs

This can leave a historical full-policy timing opportunity visible after a fast-path push. That is
intentional: a skipped stage is not closure proof. The repair is either a subsequent full-policy
hook row within budget or a separate performance change, not a broad clean row from a different hook
shape.
