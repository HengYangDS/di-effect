# Delta: Runtime Readiness

## ADDED Requirements

### Requirement: Canonical Repo Runtime Readiness Is Temporal-First

Canonical repo-system runtime readiness MUST evaluate the governed Temporal execution stack and MUST
not require optional external orchestrator stacks that belong to capability-specific validation.

#### Scenario: default runtime doctor checks the Temporal execution stack only

- GIVEN an operator runs the canonical unattended runtime readiness flow
- WHEN readiness is evaluated for the repo-system rail
- THEN Temporal services, worker liveness, and schedule health MUST be part of the readiness
  contract
- AND Airflow, Dagster, Prefect, and DolphinScheduler MUST NOT be required for that default kernel
  readiness result

#### Scenario: capability-specific scheduler validation stays optional

- GIVEN a targeted proof lane validates one Airflow, Dagster, Prefect, or DolphinScheduler surface
- WHEN that validation runs
- THEN it MAY fail or pass independently as capability-specific evidence
- BUT the absence of those optional stacks MUST NOT redefine canonical repo-kernel runtime
  unreadiness
