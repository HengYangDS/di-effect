# Tasks: Clarify Temporal Execution Boundaries

---

## Status

- State: archived
- Progress: 15/15 completed
- Last Updated: 2026-04-19

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions or record why design is lightweight.

---

## Implementation

- [x] 1.1 Add delta specs that separate durable execution shells from external orchestrator
  adapters.
- [x] 1.2 Update ADR and runtime-playbook text so Temporal, Argo, Airflow, and Dagster roles are
  explained consistently.
- [x] 1.3 Move Temporal worker-domain helpers into a worker-owned package namespace.
- [x] 1.4 Update scripts, runtime config loaders, and domain-boundary checks to the new import path.
- [x] 1.5 Update targeted tests to the new worker namespace and package-boundary expectations.
- [x] 1.6 Remove the `di_effect_orchestration.workers.temporal_autonomy` compatibility facade and
  bind consumers to focused worker modules directly.
- [x] 1.7 Promote the remaining `temporal_autonomy_*` sibling family into the canonical
  `di_effect_orchestration.workers.temporal` subpackage.

---

## Validation

- [x] 2.1 Run `openspec validate --changes`.
- [x] 2.2 Run targeted unit validation for the moved Temporal worker boundary.
- [x] 2.3 Update task state and evidence after verification.
- [x] 2.4 Re-run targeted validation after removing the remaining compatibility residue.
- [x] 2.5 Re-run targeted validation after converging the worker family into `workers/temporal`.
