# Tasks: CLI Cyclopts JSON Rendering Leaf Migration

---

## Status

- State: archived
- Progress: 9/9 completed
- Last Updated: 2026-06-04

## Implementation

- [x] Convert `repo.check.quality.json-rendering` to a Cyclopts app while preserving scoped options,
  cache behavior, and collector ownership.
- [x] Change the command registry binding to `cyclopts_app`.
- [x] Add `repo.check.quality.json-rendering` to the Cyclopts pilot command authority.
- [x] Extend focused unit tests for the entrypoint, config contract, registry binding, and pilot
  policy.

## Validation

- [x] Run focused JSON rendering, registry, framework, config, inventory, and policy-static tests.
- [x] Run command probes for help, changed-scope execution, CLI framework policy, CLI config, and
  help-contract.
- [x] Run changed-scope layout, OpenSpec, docs, skill, and policy gates.
- [x] Archive the OpenSpec change and rerun archive/live-spec validation.
- [x] Commit, close out the task branch, push `dev` and `master`, and observe GitLab pipelines to
  success.
