# Delta: Kernel

## ADDED Requirements

### Requirement: Durable Transition Execution Has One Canonical Runtime Owner

The repository kernel MUST separate durable transition execution shells from external orchestrator
adapter surfaces and MUST keep exactly one canonical repo-runtime durable executor at a time.

#### Scenario: Temporal remains the repo-kernel durable executor

- GIVEN repo-owned unattended execution runs through the governed local runtime stack
- WHEN maintainers classify the workflow technologies involved
- THEN Temporal MUST be treated as the durable transition executor for repo-system transitions
- AND Airflow, Dagster, Prefect, and DolphinScheduler MUST NOT become co-equal kernel runtime owners
  solely because the repository can export capability workflows to them

#### Scenario: future Argo adoption is judged as a worker-shell replacement question

- GIVEN maintainers evaluate Argo Workflows for future durable execution
- WHEN they compare it with the current Temporal runtime
- THEN Argo MUST be treated as a candidate worker or execution shell for the same durable-transition
  subject
- AND the repository MUST NOT introduce Argo beside Temporal as a second co-equal durable executor
  for the same kernel runtime
