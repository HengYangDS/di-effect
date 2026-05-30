# Proposal: CI Evidence Global Batch Order

---

## Why

Remote CI evidence capture now orders each GitLab ref-list response from older pipelines to newer
pipelines. The retained evidence stream still shows a concrete remaining gap when one capture
requests multiple refs: `--ref dev --ref master` writes the full `dev` batch before the full
`master` batch. In the latest retained evidence, `dev` pipeline `2150` is followed by older `master`
pipelines from the same observation batch.

The scanner treats file order as the residual closure order, so one capture batch should not encode
time moving backward across refs. The smallest fix is to sort all pipeline blocks collected by one
command invocation before appending.

---

## What Changes

In scope:

- Sort all pipeline rows collected by one `di-effect ci evidence gitlab-pipelines` invocation by
  provider creation time before appending.
- Keep each block ordered as `pipeline row -> job rows`.
- Preserve failed-job retry ordering within each pipeline.
- Add focused multi-ref capture coverage.

Out of scope:

- Migrating historical evidence rows.
- Adding an indexed projection, datastore, or parser dependency.
- Changing retained remote CI row fields.
- Creating or splitting skills.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=remote-ci-evidence-capture; reuse=extend; change=GitLab
  evidence capture must order all pipeline blocks collected in one command invocation by provider
  creation time across requested refs before appending to the retained JSONL stream;
  facet:lifecycle=runtime; facet:surface=skills; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/ci/evidence/gitlab_pipelines.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_pipeline_evidence.py`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`
  - `openspec/changes/ci-evidence-global-batch-order/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing evidence remains retained fact history.
  - Future captures become globally ordered within the command invocation.
  - No provider mutation is introduced.
