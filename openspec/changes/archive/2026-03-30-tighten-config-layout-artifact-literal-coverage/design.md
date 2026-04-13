# Design: Tighten config-layout artifact literal coverage

______________________________________________________________________

## Context

This change is deliberately lightweight. `check_config_layout.py` already declares the governed
artifact-literal families and already points OpenSpec and collaboration literals at their canonical
SSOT defaults modules.

The missing piece is explicit proof coverage: the repository should record that hard-coded literals
outside those defaults modules are violations, while the defaults modules themselves stay exempt.

______________________________________________________________________

## Decisions

- Decision: route the delta through `proof-baseline`.

  - Rationale: the stable invariant is shared artifact-path defaults governance, not proof-lane
    orchestration or checker scheduling.

- Decision: add regression tests instead of changing checker semantics.

  - Rationale: the runtime policy already exists; this change should prove and document it rather
    than widen scope.

- Decision: keep `openspec_artifact_defaults.py` and
  `collaboration_artifact_defaults.py` as the only exempt tracked modules for these literal
  families.

  - Rationale: exemptions belong only at the canonical defaults source, not at arbitrary consumer
    call sites.

______________________________________________________________________

## Risks / Non-Goals

- Risk: future contributors may assume the new tests widened policy semantics.

  - Mitigation: the proposal and spec delta both state that behavior is existing and only the proof
    contract is being tightened.

- Non-goal: changing ownership of learning, completions, diagrams, or other artifact-default
  surfaces in this tranche.
