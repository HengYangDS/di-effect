# Design: Recover Fast Proof And Bootstrap Contracts

______________________________________________________________________

## Context

This repair slice crosses two behavior families that surfaced immediately after the Windows Python
environment rebuild:

- fast proof entrypoints must stay executable on Windows without path-length regressions; and
- shared bootstrap or archive helpers must keep their branch-resolution and filesystem behavior
  stable even after internal helper refactors or boundary cleanup.

The failures were not new feature requests. They were contract regressions exposed by running the
real fast test and policy lanes end to end on a fresh workstation.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep `python -m scripts.run.run_tests --fast` runnable on Windows without forcing a long
  repo-local pytest temp root.
- Preserve governed proof compatibility surfaces after helper extraction and structured-report
  cleanup.
- Keep shared bootstrap and archive helpers aligned on explicit branch upstream resolution and
  allowed Windows path handling.

**Non-Goals:**

- Introduce new proof lanes.
- Change branch-role policy or remote publication rules.
- Redesign pytest fixture layout or task closeout workflows.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - the tracked `proof-lane-execution` and `control-plane-coordination` capability specs
  - the repository OpenSpec change workflow under `openspec/changes/`

- Repo-local extensions retained:

  - `scripts.run.run_tests` as the governed fast proof entrypoint
  - shared bootstrap and archive helpers in `di_effect_tooling.git` and
    `di_effect_tooling.repo`
  - generated repo policy artifacts refreshed by the existing maintenance commands

- Rejected parallel workflow:

  - bypassing the failing proof or policy checks instead of restoring the tracked contracts

______________________________________________________________________

## Decisions

- Decision: direct Windows `run_tests` without an explicit `--basetemp` defers temp-root
  selection to pytest or tracked conftest defaults instead of forcing a long repo-local path.
  This keeps the direct fast entrypoint runnable while preserving the changed-test contract that
  explicitly passes a short managed temp root when required.
- Decision: governed proof repairs keep compatibility helper names and structured report payloads
  stable for supported proof callers. Internal refactors may narrow implementations, but the proof
  surface must remain executable without forcing unrelated test retargeting.
- Decision: shared git upstream resolution accepts an explicit branch name and task archive helpers
  use boundary-safe local Windows path handling instead of importing a private helper from another
  package boundary.

______________________________________________________________________

## Risks / Trade-offs

- Risk: direct Windows temp roots may vary by host when pytest chooses the default location.
  Mitigation: only the direct no-`--basetemp` path changes; governed changed-test flows still pass
  their managed short temp root explicitly.
- Risk: keeping compatibility wrappers could preserve temporary shim surfaces longer than ideal.
  Mitigation: limit the wrappers to governed proof callers and retire them in a dedicated follow-up
  change once dependent tests move.
- Risk: multiple repair threads could drift from the shared bootstrap helper contract again.
  Mitigation: route explicit-branch and local archive fixes through the shared helper layer instead
  of copying behavior into script-local code.

______________________________________________________________________

## Migration Plan

- Land the repair and refreshed generated artifacts together.
- Keep the OpenSpec change active until `run_policy --mode fast` passes in the task worktree.
- Archive the change during normal task closeout once the live specs are synchronized.

______________________________________________________________________

## Open Questions

- None.
