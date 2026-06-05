# Tasks: examples-current-state-content

---

## Status

- State: archived
- Progress: 19/19 completed
- Last Updated: 2026-06-06

---

## Change Preparation

- [x] 0.1 Read Tao, the agent guide, active directives, existing examples docs, relevant specs, and
  transition pack catalog implementation.
- [x] 0.2 Confirm the task runs in a linked `task/*` worktree and sync control-plane state.
- [x] 0.3 Create the OpenSpec change for examples current-state content.

---

## Implementation

- [x] 1.1 Rewrite the examples root README around current proof and support boundaries.
- [x] 1.2 Add current LTS support lookup to the examples index and reference docs.
- [x] 1.3 Rewrite data-platform and selected leaf README surfaces around capability-pack lowering
  and provider/target boundaries.
- [x] 1.4 Remove obsolete solution-layer and stage-posture wording from public example entrypoint
  docstrings.
- [x] 1.5 Rename public and integration-facing stage/PoC example builders, payload subjects, and
  smoke-test stories to semantic example subjects without compatibility wrappers.
- [x] 1.6 Bound the DataHub example to local payload evidence instead of optional portal emission.
- [x] 1.7 Normalize example ownership metadata and test labels to concrete `data-platform` or
  `quant-research` responsibility.
- [x] 1.8 Replace DSL example runtime-target claims with runtime-independent projection wording.
- [x] 1.9 Update pipeline DSL examples to current `Param[...]`, `compile_pipeline(...)`, and
  `run_pipeline_locally(...)` usage.
- [x] 1.10 Fix local plan-runner override filtering for multi-step `Param[...]` examples and add a
  focused regression test.

---

## Validation

- [x] 2.1 Run residual scans for obsolete stage/PoC/DataHub emit/provider-target wording.
- [x] 2.2 Compile touched example and example-test Python surfaces.
- [x] 2.3 Format touched Markdown files.
- [x] 2.4 Run focused orchestration projection guard, plan-runner regression, pipeline DSL examples,
  and examples/data-platform smoke tests.
- [x] 2.5 Run changed-scope pre-commit hooks for touched files.
- [x] 2.6 Run OpenSpec validation, live-spec diff, and change-completeness gates.
