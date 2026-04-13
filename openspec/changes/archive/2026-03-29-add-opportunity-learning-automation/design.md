# Design: Add Opportunity Learning Automation

______________________________________________________________________

## Context

Autonomous maintenance previously tuned skill opportunities inline and synced refactor work with a thinner contract surface. The current implementation adds a shared learning bundle, refactor causality capture, and explicit policy-driven refactor sync wiring.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Keep opportunity learning in one unattended proof-lane bundle.
- Capture refactor causality evidence in the same summary surface as skill causality.
- Reuse shared artifact-path defaults without breaking existing imports.

**Non-Goals:**

- Create a new capability for opportunity learning.
- Replace official OpenSpec lifecycle surfaces with repo-local workflow shortcuts.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/add-opportunity-learning-automation/`.

- Repo-local extensions retained:

  - Shared repo artifact defaults and autonomous evolve helpers that implement the proof-lane behavior.

- Rejected parallel workflow:

  - Separate ad hoc docs-only approval for the tuning bundle, because the behavior already changes executable proof-lane orchestration.

______________________________________________________________________

## Decisions

- Keep ownership under `proof-lane-execution` because the invariant is end-to-end unattended proof-lane behavior, not a new standalone subsystem.
- Run skill and refactor tuning through `run_opportunity_learning_tune` so schedule maintenance and autonomous evolve share one orchestration surface.
- Persist refactor causality reports beside skill causality reports so proof evidence remains symmetric across both opportunity lanes.
- Preserve compatibility for existing artifact-path imports through module-level compatibility lookup instead of duplicating path literals.

______________________________________________________________________

## Risks / Trade-offs

- Risk: bundling more tune steps increases unattended lane breadth.

  - Mitigation: keep profile-driven canary/full policy controls and covered unit tests.

- Risk: compatibility access for legacy constants can drift silently.

  - Mitigation: keep the compatibility shim minimal and local to one defaults module.

______________________________________________________________________

## Migration Plan

- Land the bundled runner, refactor causality helpers, and schedule integration together.
- Validate with Ruff, module-layout, and pre-commit gates.
- Archive the change only after the live proof-lane spec absorbs the delta.

______________________________________________________________________

## Open Questions

- None for this change set.
