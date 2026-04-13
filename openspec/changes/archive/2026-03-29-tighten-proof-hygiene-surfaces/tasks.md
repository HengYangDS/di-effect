# Tasks: Tighten proof hygiene surfaces

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Route markdown normalization and generated inventory cleanup through tracked proof
  capabilities instead of one-off hygiene edits.
- [x] 0.2 Confirm the remaining failures come from canonical-form drift, helper-boundary
  violations, and missing spec coverage rather than from runtime regressions.

______________________________________________________________________

## Implementation

- [x] 1.1 Normalize redundant markdown blank lines after protected-block restoration.
- [x] 1.2 Keep quality inventory helper reuse inside private script wrappers that satisfy script
  boundary policy.
- [x] 1.3 Refresh governed docs and generated inventory views to stable SSOT links.

______________________________________________________________________

## Validation

- [x] 2.1 Add or refresh regression coverage for markdown normalization and quality inventory
  behavior.
- [x] 2.2 Run targeted `ruff check` for touched markdown, inventory, and repo-governance modules.
- [x] 2.3 Run targeted `pytest --no-cov` for markdown and inventory surfaces.
- [x] 2.4 Run `python -m scripts.generate.generate_quality_tool_inventory --check`.

______________________________________________________________________

## Closeout

- [x] 3.1 Validate active OpenSpec changes and push the branch to `origin/dev`.
