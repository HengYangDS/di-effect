# Tasks: Agent-Agnostic OpenSpec Skills

______________________________________________________________________

## Status

- State: archived
- Progress: 13/13 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm modified capabilities and delta spec coverage for agentic, governance, and quality.
- [x] 0.2 Confirm generic tracked skill layout and repository-specific extension boundary.
- [x] 0.3 Confirm runtime default renames that are required for backend neutrality.

______________________________________________________________________

## 1. Shared Skills

- [x] 1.1 Create tracked agent-agnostic OpenSpec action skills under `skills/openspec-*`.
- [x] 1.2 Update `skills/README.md` and `skills/di-effect-openspec-workflow/` to use the shared skill layer instead of `.codex/`.

______________________________________________________________________

## 2. Live Guidance

- [x] 2.1 Update live OpenSpec specs and repository docs to remove `.codex/` as a normative workflow surface.
- [x] 2.2 Keep di-effect-specific policy guidance as an extension of the shared OpenSpec skill contract.

______________________________________________________________________

## 3. Neutrality Enforcement

- [x] 3.1 Add a repository check that blocks vendor-specific root bridge contracts in live workflow surfaces.
- [x] 3.2 Add or update tests for the new guidance-neutrality contract.

______________________________________________________________________

## 4. Runtime Defaults

- [x] 4.1 Rename backend-biased agent workflow defaults such as `codex-local`.
- [x] 4.2 Rename handoff recovery path defaults from `codex_session_handoffs` to an agent-neutral root and update tests.

______________________________________________________________________

## 5. Validation

- [x] 5.1 Run focused OpenSpec, lint, and unit validation for the changed workflow surfaces.
- [x] 5.2 Update task state and archive the change once all work is complete.
