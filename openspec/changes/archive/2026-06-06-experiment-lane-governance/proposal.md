# Proposal: Experiment Lane Governance

---

## Why

The repository already supports local parallel mutation through task worktrees, but it lacks a
bounded way to run competing PoC candidates before choosing an implementation path. That gap pushes
agents toward either speculative design prose or broad task branches that mix exploration,
comparison, and final implementation.

An experiment lane should make concept validation executable without creating a second workflow
authority. It needs to preserve OpenSpec as change truth, `control_plane` as local execution state,
`task/*` as local execution branches, `integration/*` as local proof refs, and `submit/*` as the
only publishable review projection.

---

## What Changes

In scope:

- Define an Experiment Lane contract for OpenSpec-scoped PoC work that compares multiple candidate
  worktrees before final implementation.
- Require an experiment brief, candidate tasks, retained evidence, a comparison matrix, and explicit
  winner or rejection dispositions.
- Keep candidate branches under `task/*` and route selected winners through the existing task
  closeout and optional `submit/*` export path.
- Require rejected and deferred candidates to close as evidence, not as hidden abandoned worktrees.
- Add bounded command surfaces for candidate worktree creation, selected winner absorption, and
  non-winning candidate disposition/optional cleanup while reusing existing task-worktree and
  closeout helpers.

Out of scope:

- Adding new public branch roles such as `poc/*`, `experiment/*`, or `trial/*`.
- Changing GitLab projection policy, protected branch policy, or official OpenSpec lifecycle
  semantics.
- Treating local experiment evidence as accepted architecture truth without an OpenSpec, ADR, or DEC
  record.
- Automatically choosing a winner, publishing candidate branches remotely, or deleting loser state
  without explicit disposition evidence and cleanup flags.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=experiment-lane; reuse=extend; change=local PoC
  experimentation must use bounded candidate task worktrees, retained comparison evidence, and
  explicit absorption or rejection dispositions while preserving the existing
  `task/* -> integration/* -> submit/*` branch-role contract; facet:lifecycle=implementation,
  validation,archive; facet:surface=docs,schema,cli; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/tooling/repo/module_dependency_contracts.toml`
  - `openspec/specs/control-plane-coordination/spec.md`
  - `openspec/changes/experiment-lane-governance/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/experiment/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/experiment/`
  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/task_branch_experiment.json
    ```

  - `resources/locks/cli-help-contract.lock.json`
  - `docs/guides/reference/runbook-registry.md`
  - `docs/_meta/catalog.json`
  - `tests/unit/di_effect_tooling/repo/task_branch/test_experiment_*.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- Interfaces, migrations, or operational risks:

  - This slice adds governance, read-only reporting, and bounded mutation wrappers over existing
    task-worktree, closeout, retirement, and archive helpers.
  - Mutation tooling remains additive to the `di-effect` command plane and must not publish
    candidate task branches remotely.
  - Experiment evidence under `var/evidence/` or `var/artifacts/` remains evidence; accepted
    decisions must be recorded back into OpenSpec or decision records.
