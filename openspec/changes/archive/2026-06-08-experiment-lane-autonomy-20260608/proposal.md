# Proposal: Experiment Lane Autonomy Artifacts

---

## Why

The first experiment-lane implementation made candidate worktrees, status, comparison, audit,
absorption, and disposition executable. The remaining gap is scale: agents and humans still need a
retained plan, a bounded matrix generator, stronger readiness rules, and a retrospective artifact so
experiments can become repeatable evidence loops rather than one-off branch comparisons.

Without those artifacts, autonomous exploration can still depend on chat memory or terminal output
for the hypothesis, scoring rubric, and final lesson. That weakens closeout and makes it harder to
reuse successful patterns.

---

## What Changes

In scope:

- Add an experiment plan artifact that records hypothesis, success criteria, rubric, candidate list,
  matrix axes, and agent loop steps.
- Add a matrix candidate command that expands bounded design axes into local `task/*` candidate
  worktrees.
- Enrich comparison reports with diff-derived absorption metrics and plan readiness.
- Strengthen strict audit so winner absorption requires a valid plan, comparison decision,
  candidate evidence, and loser dispositions.
- Add a retrospective command that writes retained JSON and Markdown closure artifacts.
- Document the complete experiment lane runbook.

Out of scope:

- Adding new public branch roles.
- Publishing `task/*`, `integration/*`, or experiment candidate refs remotely.
- Automatically choosing a winner.
- Replacing OpenSpec, ADR, DEC, task closeout, or `submit/*` review authority.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=experiment-lane-autonomy; reuse=extend; change=experiment
  lanes retain plan, matrix, comparison, audit, and retrospective artifacts so autonomous PoC
  exploration can close through existing local task worktree governance; facet:lifecycle=planning,
  implementation,validation,archive; facet:surface=cli,docs,schema; facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/experiment/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/cli/experiment/`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_experiment/operations.py`
  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/task_branch_experiment.json
    ```

  - `tests/unit/di_effect_tooling/repo/task_branch/test_experiment_*.py`
  - `tests/unit/di_effect_cli/test_repo_commands.py`

- Affected docs/specs:

  - `docs/guides/reference/experiment-lane-runbook.md`
  - `docs/guides/reference/README.md`
  - `openspec/specs/control-plane-coordination/spec.md`
  - `resources/locks/cli-help-contract.lock.json`

---

## Verification

- Focused experiment and CLI tests.
- CLI help contract rewrite/check.
- DocOS registry sync.
- OpenSpec validation and archive.
- Changed-range policy before task closeout.
