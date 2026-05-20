# agent-surface-contracts Spec Delta

## ADDED Requirements

### Requirement: Empty Design-Prep Terminal Queue Selects Epoch Switch

The global execution capsule MUST distinguish an empty retained current-LTS design-prep terminal
queue from an unknown design-prep state.

#### Scenario: empty terminal queue selects Python 3.12 epoch switch

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the retained design-prep terminal slice queue has zero current-LTS actionable entries
- AND the retained design-prep terminal slice queue has zero total entries
- AND the design-prep deferred pack ledger has zero deferred entries
- WHEN `di-effect repo autonomy execution-capsule --output json` is emitted
- THEN the capsule MUST set `design_prep.current_lts_terminal` to `true`
- AND it MUST set `next_action.kind` to `switch-python312-epoch`
- AND it MUST NOT fall back to a generic inspect action
- AND it MUST keep `requires_human=false` and `autocontinue_allowed=true`

#### Scenario: deferred packs still select transition pack

- GIVEN governance and capability current-LTS readiness slices have landed
- AND the retained design-prep terminal slice queue has zero current-LTS actionable entries
- AND deferred post-LTS packs remain
- WHEN the execution capsule is emitted
- THEN the capsule MUST keep selecting `open-python312-epoch-transition`
- AND it MUST expose the selected deferred pack and evidence refs as bounded machine-readable fields
