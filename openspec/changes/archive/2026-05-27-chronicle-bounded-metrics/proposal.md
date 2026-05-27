# Proposal: Bound Chronicle Workflow Metrics Reads

---

## Why

`var/system/chronicle.jsonl` is an append-only fact stream. In the May 27, 2026 local checkout
audit, it was the largest JSONL runtime evidence file. The skill storage audit correctly treats
Chronicle as a bounded evidence stream for skill discovery, but agentic workflow weekly metrics
still read the Chronicle stream from the beginning to count task events.

That makes a routine evidence artifact behave like a full-stream query. The fix should not add a new
database, parser dependency, or parallel index. The first-principles correction is to reuse the
existing canonical JSONL tail helper and make the metrics read window explicit.

---

## What Changes

In scope:

- Read Chronicle-backed workflow metrics through a row+byte-bounded tail window.
- Preserve the existing `throughput` counters while adding explicit window metadata to the weekly
  metrics artifact.
- Update the agent evidence stream contract and focused tests.

Out of scope:

- Replacing Chronicle JSONL as the write-side primitive.
- Adding SQLite, DuckDB, `orjson`, or any new parser/storage dependency.
- Changing control-plane task-state reconstruction paths that require full transition replay.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-evidence-streams; reuse=extend; change=agentic workflow
  metrics must use a row+byte-bounded Chronicle tail window and retain the selected window metadata;
  facet:surface=skills; facet:lifecycle=validation

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/workflow/execution/support/summary.py`
  - `tests/unit/di_effect_tooling/workflow/execution/test_agentic_workflow.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/evidence/storage.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Operational risks:

  - Metrics now report counts over the retained tail window rather than silently scanning the full
    Chronicle stream.
  - Full replay remains available through the existing Chronicle loaders for state reconstruction
    paths that require it.
