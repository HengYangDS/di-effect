# Proposal: CI Evidence Temporal Order

---

## Why

Remote CI evidence is an append-only fact stream, and the skill scanner interprets row order as the
closure order for scheduler and runtime residuals. GitLab ref-list APIs return pipelines newest
first, so the current capture path can append current successful pipelines before older pipelines
and jobs from the same observation batch. That makes the tail of a capture look older than the start
of the same capture and weakens the evidence-storage posture without requiring a new storage engine.

The smallest fix is to preserve JSONL as the SSOT fact stream while writing list-captured pipelines
from older to newer inside each observed batch.

---

## What Changes

In scope:

- Order GitLab list-captured pipeline blocks by provider creation time before appending evidence.
- Keep job rows ordered from failed/retried jobs to subsequent successful retries within each
  pipeline.
- Clarify retained remote CI evidence guidance so file order is treated as observation closure
  order, not as a prompt-sized latest-tail shortcut.
- Add focused coverage for ref-list capture ordering.

Out of scope:

- Adding SQLite, Parquet, sharding, or a new projection.
- Adding `orjson` or another parser dependency.
- Changing the retained remote CI JSONL row schema.
- Creating or splitting skills.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence-capture; reuse=extend; change=GitLab
  ref-list evidence capture must append pipeline observation blocks from older to newer provider
  creation order so JSONL file order remains compatible with residual closure semantics;
  facet:lifecycle=runtime; facet:surface=skills; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/evidence/gitlab_pipelines.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_pipeline_evidence.py`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`
  - `skills/di-effect-skill-portfolio-governance/references/skill_evolution_reference.md`
  - `openspec/changes/ci-evidence-temporal-order/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing evidence remains valid; this only changes future append order for list captures.
  - Explicit `--pipeline-id` capture stays read-only and schema-compatible.
  - Bounded JSONL readers stay the storage mechanism; no dependency or datastore migration is
    introduced.
