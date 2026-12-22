# pipeline-ir Delta

## ADDED Requirements

### Requirement: Orchestration IR declares the kit-owned graph

The kit MUST declare the orchestration IR: `AssetDecl`, `Cut`, `Check`, `LatePolicy`, `Resource`
and `Backfill`, each validated and immutable. A compiled orchestration plan MUST carry the
declarations read from metadata, and an invalid declaration MUST be refused. A quarantine late
policy MUST require a window.

#### Scenario: A compiled plan carries the declarations

- GIVEN a pipeline with a dataset id, partition key, resource, quality checks, backfill budget and
  a quarantined late policy
- WHEN the orchestration plan is compiled
- THEN the plan MUST carry the asset declaration, the backfill and the cut type, and each task MUST
  carry its resource, late policy and checks
- AND the plan and task payloads MUST include them
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_compilation_carries_the_declarations_and_payload,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_quality_metadata_declares_blocking_dqc_checks

#### Scenario: Declarations came from metadata

- GIVEN resource, asset, backfill, late policy and check metadata
- WHEN the declarations are read
- THEN each field MUST come from its declared key and absent keys MUST leave no declaration or the
  documented default
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_resource_reads_metadata_and_projects_cpu_memory_queue_priority_identity,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_late_policy_defaults_to_reprocess_and_quarantine_requires_a_window,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_asset_declaration_validates_identity_and_reads_metadata,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_backfill_reads_budget_and_concurrency_from_metadata

#### Scenario: An invalid declaration is refused

- GIVEN a non-positive cpu, memory or budget, a non-identifier queue, a bad service account, an
  unknown check class or late policy, or a quarantine policy without a window
- WHEN the declaration is built
- THEN it MUST be refused with a value error
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_resource_refuses_invalid_values,
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_check_declaration_validates_class_timeout_and_blocking

#### Scenario: The cut is the run manifest cut

- GIVEN the orchestration IR
- WHEN `Cut` is imported
- THEN it MUST be the run manifest's cut type
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_cut_is_the_lake_manifest_cut

### Requirement: Resources reach the partition Pod

`resource.cpu`, `resource.memory_mb`, `resource.queue`, `resource.priority` and
`resource.service_account` MUST reach the partition Pod: requests and limits MUST equal the
declared cpu and memory, the service account, priority class and Kueue LocalQueue label MUST be
the declared ones, and the engine memory limit MUST NOT exceed the Pod limit and MUST reach the
container. A Pod without a service account MUST be refused. Dagster run tags MUST carry cpu and
memory.

#### Scenario: A partition Pod carries requests, limits and a service account

- GIVEN a resource with cpu, memory, queue, priority and a service account
- WHEN the Pod manifest is built
- THEN its container requests and limits MUST equal the resource, its service account and priority
  class MUST be the declared ones, and its queue label MUST be the declared queue
- Acceptance:
  tests/unit/di_effect_orchestration/test_kubernetes_shell.py::test_a_partition_pod_carries_requests_limits_and_a_service_account

#### Scenario: An anonymous Pod or an oversized engine limit is refused

- GIVEN a resource without a service account, or an engine memory limit above the Pod memory limit
- WHEN the Pod manifest is built
- THEN it MUST be refused
- Acceptance:
  tests/unit/di_effect_orchestration/test_kubernetes_shell.py::test_a_pod_refuses_a_missing_service_account_or_an_oversized_engine_limit

#### Scenario: Dagster run tags carry the resource

- GIVEN metadata with cpu, memory, service account, priority and a queue
- WHEN provider policies are compiled
- THEN Dagster's run tags MUST carry cpu, memory, service account and priority beside the queue
- Acceptance:
  tests/unit/di_effect_orchestration/test_provider_policies.py::test_compile_provider_policies_projects_supported_provider_facets

### Requirement: Backfill stays in budget

`backfill.budget_core_hours` MUST bound a backfill's CPU core-hours; `backfill.max_runs` is
concurrency and MUST NOT act as the budget. A backfill plan MUST select partitions in declared
order while `resource.cpu * estimate_hours` fits the budget and defer the rest; a partition that
would exceed the budget MUST NOT be selected. A repeated partition or non-positive budget or
estimate MUST be refused.

#### Scenario: The plan stays inside the budget

- GIVEN three partitions, a resource cpu, an estimate per partition and a budget
- WHEN the backfill is planned
- THEN the selected partitions MUST fit the budget in declared order and the rest MUST be deferred
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_plan_backfill_stays_in_budget_and_defers_the_rest

#### Scenario: A partition that would overspend is never selected

- GIVEN a partition whose cost exceeds the budget, or a bad estimate or repeated partition
- WHEN the backfill is planned
- THEN the partition MUST be deferred, or the plan MUST be refused
- Acceptance:
  tests/unit/di_effect_orchestration/test_orchestration_ir.py::test_plan_backfill_refuses_bad_input_and_never_overspends

### Requirement: One export pipeline runs on a real orchestrator

A compiled export pipeline MUST run on the Dagster execution engine through the Dagster adapter:
the job MUST execute its tasks and write the exported partition, and the Pod manifest and backfill
plan MUST come from the same compiled task.

#### Scenario: An export pipeline runs on Dagster

- GIVEN a compiled two-step export pipeline with a resource, checks and a backfill budget
- WHEN its Dagster job runs on the Dagster engine
- THEN the run MUST succeed, the partition file MUST be written, and its Pod manifest and backfill
  plan MUST be derived from the compiled task
- Acceptance:
  tests/unit/di_effect_orchestration/test_dagster_export_run.py::test_one_export_pipeline_runs_on_dagster_with_a_partition_pod_and_budget
