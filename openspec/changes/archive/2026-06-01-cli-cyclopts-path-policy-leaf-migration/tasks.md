# Tasks: CLI Cyclopts Path Policy Leaf Migration

---

## Status

- State: archived
- Progress: 6/6 completed
- Last Updated: 2026-06-01

---

## Change Preparation

- [x] 0.1 Capture the current `repo.check.paths.glob-selectors` and
  `repo.check.paths.resolution-wrappers` command shape and policy delegation boundary.
- [x] 0.2 Add OpenSpec runtime-readiness delta for the path policy Cyclopts leaves.

## Implementation

- [x] 1.1 Add the two path policy command ids to the bounded Cyclopts pilot policy and command
  registry.
- [x] 1.2 Convert the path policy check leaves to the governed Cyclopts app pattern.
- [x] 1.3 Update focused path, CLI config, pilot, policy, root-help, and help-contract proof
  surfaces.

## Validation

- [x] 2.1 Run focused path policy, CLI framework, CLI config, command-plane pilot, root-help,
  OpenSpec, docs, skill, layout, and policy validation.
