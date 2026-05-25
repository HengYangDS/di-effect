# Design: Docs Step Label Flush

---

## Problem

`run_labeled_steps_partitioned` executes a serial primary phase followed by a parallel secondary
phase. The primary phase uses `run_labeled_steps_serial`, which falls back to `_default_emit`.
`_default_emit` writes a full line and flushes stdout before command execution.

The secondary phase used `emit or print`. When callers did not pass a custom emitter, secondary
labels could stay buffered while subprocess output streamed immediately. In docs checks this made
`Check ...` labels appear after the checks had already completed.

---

## Decision

Make the secondary phase use the same default emitter as every other labeled-step path:

`emit_fn = emit or _default_emit`

This keeps one owner for default step-label output and removes the behavioral split between serial
and parallel proof-lane labels.

---

## Alternatives Rejected

- Pass a docs-specific emitter from `docs check fast`: this treats one symptom and leaves the shared
  executor inconsistent.
- Force subprocess capture and replay: this would change diagnostic streaming behavior and add
  latency.
- Disable parallel docs steps: this would avoid the symptom by weakening the fast lane.
