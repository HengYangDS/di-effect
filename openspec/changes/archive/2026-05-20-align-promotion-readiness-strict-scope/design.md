# Design: Align Promotion Readiness Strict Scope

---

## Context

Promotion-readiness is intended to left-shift strict push failures. Its strict Markdown gate used
`docs check quality markdown-format --cache`, while strict push runs the full-policy Markdown format
check without the stale-cache shortcut. That mismatch allows a fresh readiness proof to pass before
strict push rejects the same publication range.

The capsule already computes `iteration_preflight.strict_push_ready` from fresh proof state, but the
compact summary still exposes raw fail-closed payload readiness as the apparent promotion payload
state. That is accurate as a raw payload fact, but not as the actionable publication state.

## Decision

The promotion-readiness `strict-mdformat` gate uses the uncached
`docs check quality markdown-format` command over the changed Markdown target set. The remediation
remains `docs format markdown --include-ssot`.

The execution capsule keeps raw payload fields, and adds effective promotion fields derived from the
iteration preflight projection:

- `effective_promotion_ready`
- `effective_blocking_gate_count`
- `effective_blocking_gates`

The summary line reports effective readiness so the human-facing capsule matches the strict-push
action recommendation.
