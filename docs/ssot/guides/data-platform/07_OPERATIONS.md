# Operations

Status: Active
Last Updated: 2026-03-23


## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

- [Platform KPIs and SLOs](02_PLATFORM_KPIS_AND_SLOS.md)

- [SLI/SLA Dashboard Template (Minimal)](03_SLI_SLA_DASHBOARD_TEMPLATE_MINIMAL.md)

- [Tier-Based Overrides (Minimal)](04_TIER_BASED_OVERRIDES_MINIMAL.md)

- [Data Map SLA and Refresh
  Cadence](04_TIER_BASED_OVERRIDES_MINIMAL.md#data-map-sla-and-refresh-cadence)

- [Data Map SLA Exceptions](04_TIER_BASED_OVERRIDES_MINIMAL.md#data-map-sla-exceptions)

- [Unified Resource Policy - Compute + IO](05_UNIFIED_RESOURCE_POLICY_COMPUTE_IO.md)

- [Workload Classification and Scheduling
  (Minimal)](06_WORKLOAD_CLASSIFICATION_AND_SCHEDULING_MINIMAL.md)

- [Tenant Migration and Merge](07_TENANT_MIGRATION_AND_MERGE.md)

- [Script Registry and Promotion](08_SCRIPT_REGISTRY_AND_PROMOTION.md)

**Continued**:

- [Script Hash Pinning and Rollback](09_SCRIPT_HASH_PINNING_AND_ROLLBACK.md)
- [Script Registry Contract - Minimal](10_SCRIPT_REGISTRY_CONTRACT_MINIMAL.md)
- [Integration Rollout Runbook (Minimal)](11_INTEGRATION_ROLLOUT_RUNBOOK_MINIMAL.md)
- [RACI - Registry, Orchestration, Runtime](12_RACI_REGISTRY_ORCHESTRATION_RUNTIME.md)

## Platform KPIs and SLOs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Tie platform health to observable contracts.

Key takeaways:

- Metrics are policy-driven and adapter-emitted.
- Targets vary by environment, but names stay stable.
- Exceptions are time-bound and auditable.

| Metric                | Signal/Source                                                        | Dev/Test/Prod Target                              | Notes                                       |
| --------------------- | -------------------------------------------------------------------- | ------------------------------------------------- | ------------------------------------------- |
| Freshness SLA         | `data.freshness.s` (scheduler lag; threshold: `obs.freshness_sla_s`) | Dev: best-effort; Test: \<= 2x SLA; Prod: \<= SLA | Derived from hooks and audit events         |
| Success rate          | `pipeline.run.count` + `step.completed` (orchestrator)               | Dev >= 95%; Test >= 98%; Prod >= 99%              | Avoid high-cardinality tags beyond `run_id` |
| Data volume           | `data.volume.rows` (bounds: `obs.volume.min` / `obs.volume.max`)     | in bounds                                         | Bounds defined in metadata                  |
| Quality pass          | `quality.pass` (quality adapter)                                     | Dev >= 90%; Test >= 95%; Prod >= 99%              | Fail or warn by policy                      |
| Audit completeness    | `audit.degraded` (audit sink)                                        | Dev warn; Test warn; Prod 0                       | Prod is fail-fast                           |
| Catalog refresh lag   | `catalog.refresh.lag_s` (catalog adapter)                            | Dev best-effort; Test \<= 2x SLA; Prod \<= SLA    | Data map staleness signal                   |
| Lineage refresh lag   | `lineage.refresh.lag_s` (lineage adapter)                            | Dev best-effort; Test \<= 2x SLA; Prod \<= SLA    | Data map staleness signal                   |
| Data map UI p95       | `data.map.ui.p95_ms` (UI)                                            | Dev \<= 1500; Test \<= 1200; Prod \<= 800         | UI SLO for map usability                    |
| Data map rebuild cost | `data.map.rebuild.cost` (index job)                                  | Dev warn; Test \<= budget; Prod \<= budget        | cost cap per rebuild                        |

Notes:

- Metrics listed here are emitted signals; thresholds and policy bounds live in metadata keys.
- Tier-based expectations are defined in Tier-to-Threshold Matrix (Minimal) (see
  [Tier-to-Threshold Matrix (Minimal)](../../90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)).

## SLI/SLA Dashboard Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Provide a shared dashboard layout for platform SLI/SLA review.

Panels (minimum):

| Panel         | Signals                                         | Notes             |
| ------------- | ----------------------------------------------- | ----------------- |
| Freshness SLA | `data.freshness.s` vs `obs.freshness_sla_s`     | tier overlay      |
| Quality gate  | `quality.pass`                                  | block on false    |
| Latency       | `hot.e2e_latency_ms` p95/p99                    | hot path only     |
| Lineage       | `lineage.coverage_pct`, `lineage.refresh.lag_s` | gold gated        |
| Data map      | `data.map.index.lag_s`, `data.map.ui.p95_ms`    | ops visibility    |
| Audit health  | `audit.degraded`                                | must be 0 in prod |

Notes:

- Use [Data Platform - Operations Runbook - Hot Path SLA (5s)](../07_HOT_PATH_SLA_RUNBOOK.md) for L1
  latency thresholds.
- Keep panels tagged by `catalog.tier` and `ownership.team`.

## Tier-Based Overrides (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Provide tier-specific defaults without expanding policy surface.

| Tier   | Freshness SLA (`obs.freshness_sla_s`) | Quality profile | Volume bounds (`obs.volume.*`) | Notes                |
| ------ | ------------------------------------- | --------------- | ------------------------------ | -------------------- |
| Gold   | `3600` (1 hour)                       | `strict`        | tighter bounds                 | customer-facing KPIs |
| Silver | `14400` (4 hours)                     | `standard`      | normal bounds                  | internal analytics   |
| Bronze | `86400` (24 hours)                    | `basic`         | loose bounds                   | exploratory/low risk |

Notes:

- Apply overrides by `catalog.tier`.
- Defaults align with Default Thresholds (Minimal) (see
  [Default Thresholds (Minimal)](../../90_APPENDIX/21_DEFAULT_THRESHOLDS_MINIMAL.md)).
- Tier-to-signal mapping lives in Tier-to-Threshold Matrix (Minimal) (see
  [Tier-to-Threshold Matrix (Minimal)](../../90_APPENDIX/22_TIER_TO_THRESHOLD_MATRIX_MINIMAL.md)).


## SLO Exceptions and Escalation

| Exception                  | Approval              | TTL     | Requirements              |
| -------------------------- | --------------------- | ------- | ------------------------- |
| New pipeline               | platform              | 30 days | rollout plan              |
| External dependency outage | platform              | 7 days  | incident ticket           |
| Backfill campaign          | platform + governance | 14 days | limited to defined window |

Escalation:

- A metric breach raises an alert and triggers triage.
- Minor issues are fixed in dev/test; major issues trigger an incident with rollback or patch.
- Exceptions and incidents are logged with `release.version` and `ownership.team`.
- Expired exceptions fail fast in prod.


## Quality and Lineage Closed Loop

> **Goal**: Guarantee that quality and lineage form a minimal closed loop.

Key takeaways:

- Quality results are emitted as signals and used for promotion gates.
- Lineage is derived from `inputs/outputs` plus catalog metadata.

| Stage    | Input          | Metadata keys                 | Output            |
| -------- | -------------- | ----------------------------- | ----------------- |
| Declare  | dataset ids    | `inputs/outputs`, `catalog.*` | lineage edges     |
| Validate | step outputs   | `quality.*`, `schema.*`       | `quality.pass`    |
| Emit     | hooks/adapters | `lineage.emit`, `audit.sink`  | `lineage.emitted` |
| Gate     | CI or runtime  | `quality.profile`, `sla.*`    | promote or block  |

Notes:

- Minimal lineage contract: `inputs/outputs`, `catalog.name`, `catalog.owner`.
- Minimal quality contract: `quality.checks`, `quality.severity`, `quality.profile`.
- `quality.*` refers to metadata keys; `quality.pass` is a signal emitted by the quality adapter.
- Data maps consume lineage events; no script content required.
- `lineage.emitted` is emitted only when `lineage.emit=true`.


## Data Map SLA and Refresh Cadence

> **Goal**: Keep the data map trustworthy, fresh, and usable for operations.

Key takeaways:

- Refresh cadences scale by tier; gold is near-real-time.
- Staleness is measured as signals, not metadata keys.
- UI performance is an SLO, not a best-effort.

Cadence by tier:

| Tier   | Catalog refresh target | Lineage refresh target | Search index target | Notes             |
| ------ | ---------------------- | ---------------------- | ------------------- | ----------------- |
| Bronze | \<= 24h                | \<= 24h                | daily               | best-effort       |
| Silver | \<= 6h                 | \<= 6h                 | \<= 6h              | alerts on breach  |
| Gold   | \<= 2h                 | \<= 2h                 | \<= 2h              | SLO-gated in prod |

Signals (metrics, not metadata):

| Signal                  | Source           | Target (prod) | Notes                   |
| ----------------------- | ---------------- | ------------- | ----------------------- |
| `catalog.refresh.lag_s` | catalog adapter  | \<= tier SLA  | staleness from registry |
| `lineage.refresh.lag_s` | lineage adapter  | \<= tier SLA  | staleness from events   |
| `data.map.index.lag_s`  | search/index job | \<= tier SLA  | UI index freshness      |

UI SLOs (prod):

| Metric                   | Target   | Notes                  |
| ------------------------ | -------- | ---------------------- |
| `data.map.ui.p95_ms`     | \<= 800  | catalog + lineage view |
| `data.map.ui.error_rate` | \<= 1%   | exclude 4xx            |
| `data.map.availability`  | >= 99.9% | monthly                |

Notes:

- Tier targets are policy defaults; governance can raise them.
- Staleness > 2x SLA triggers incident and re-sync.


## Data Map SLA Exceptions

> **Goal**: Allow controlled exceptions without breaking trust.

Key takeaways:

- Exceptions are time-bound and auditable.
- Gold tier exceptions require platform + governance approval.
- Expired exceptions block prod promotion.

| Exception type          | Approval              | TTL     | Requirements                 | Notes                     |
| ----------------------- | --------------------- | ------- | ---------------------------- | ------------------------- |
| New data product        | platform              | 30 days | rollout plan + owners set    | gold tier requires review |
| External catalog outage | platform              | 7 days  | incident ticket + workaround | resync after recovery     |
| Large backfill campaign | platform + governance | 14 days | scoped window + replay plan  | log `backfill.window`     |
| Ownership transition    | platform + data owner | 14 days | ownership sync plan          | update data map snapshot  |

Notes:

- Log exceptions with `release.version` and `ownership.team`.
- Include data map staleness metrics in the exception record.


## Lifecycle and Deprecation Policy

| Item          | Stage/Cadence  | Window/Support        | Notes                                          |
| ------------- | -------------- | --------------------- | ---------------------------------------------- |
| Adapter API   | warn -> remove | 2 minor -> next major | docs first; migration required                 |
| Schema change | warn -> remove | 1 minor -> next major | backward compatible only; new `schema.version` |
| Release patch | monthly        | support 90 days       | bug fixes only                                 |
| Release minor | quarterly      | support 12 months     | feature additions                              |
| Release major | yearly         | support 24 months     | breaking changes                               |

Deprecations are tied to `release.version`; adapters stay backward compatible during warn windows.
Support windows define security and critical bug fix eligibility.


## Governance, Risk, and Onboarding

| Type    | Item           | Impact/Policy               | Mitigation/Enforcement                 |
| ------- | -------------- | --------------------------- | -------------------------------------- |
| Risk    | Adapter drift  | integration failures        | parity tests + compatibility matrix    |
| Risk    | Script leakage | compliance breach           | RBAC/ABAC + redaction                  |
| Risk    | Data loss      | integrity issues            | idempotent sinks + backfill            |
| Risk    | SLA breach     | trust erosion               | SLA alerts + rollback                  |
| Risk    | Audit gaps     | regulatory risk             | `audit.degraded` fail-fast in prod     |
| Control | PII handling   | `governance.classification` | governance adapter; redaction required |
| Control | Retention      | `lifecycle.retention_days`  | storage adapter; archive before delete |
| Control | Audit          | `audit.sink`                | audit sink; append-only                |
| Control | Access         | RBAC/ABAC                   | registry + runtime; deny by default    |

Review quarterly and map mitigations to owners in RACI. Controls are validated in CI and enforced in
runtime adapters.

Onboarding checklist:

- Register team namespace and default `resource.queue`.
- Set `catalog.owner` and `catalog.tier`.
- Configure vault secrets.
- Enable audit export and lineage emission.
- Run a dev pipeline and validate `quality.*`.

Completion requires a clean policy lint and visible audit logs.

## Unified Resource Policy - Compute + IO

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Use one resource model across orchestrators, distributed compute, and IO.

Key takeaways:

- `resource.*` is the canonical policy surface.
- Orchestrators, compute, and IO each map from the same keys.
- Pool configuration stays in providers, not steps.

| Policy Key             | Orchestrators  | Dask/Ray          | IO Clients       |
| ---------------------- | -------------- | ----------------- | ---------------- |
| `resource.cpu`         | task resources | `num_cpus`        | worker pool size |
| `resource.gpu`         | task resources | `num_gpus`        | n/a              |
| `resource.memory_mb`   | task memory    | memory limits     | client pool size |
| `resource.concurrency` | pools/queues   | placement groups  | max inflight     |
| `resource.queue`       | work queue     | namespace/cluster | pool id          |

Notes:

- Use `resource.*` for scheduling and throttling.
- Pool configuration stays in providers.
- IO clients enforce `max_inflight`.

## Workload Classification and Scheduling (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Separate batch, interactive, and hot-path workloads with stable policies.

Key takeaways:

- Workload type is declared in metadata and drives scheduling.
- Hot path stays isolated from backfills and ad-hoc queries.
- Queue policy maps to `resource.queue` and concurrency caps.

| Workload       | Tag                          | Queue      | Default policy         |
| -------------- | ---------------------------- | ---------- | ---------------------- |
| Hot path       | `workload.class=hot`         | `queue.l1` | preempt + strict SLA   |
| Interactive    | `workload.class=interactive` | `queue.l2` | burstable + capped     |
| Batch/backfill | `workload.class=batch`       | `queue.l3` | best-effort + throttle |

Notes:

- Set `resource.queue` and `resource.concurrency` via policy, not inline overrides.
- Backfill runs must not consume hot path pools.

## Tenant Migration and Merge

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Allow tenant restructuring with minimal risk.

Key takeaways:

- Migrations are staged and reversible.
- Old namespaces remain read-only during transition.
- Backfills are pinned to known releases.

| Scenario      | Steps                                    | Risk Control     |
| ------------- | ---------------------------------------- | ---------------- |
| Split tenant  | clone namespace, remap queues            | dry-run in test  |
| Merge tenants | unify catalogs, re-tag tiers             | audit + approval |
| Move pipeline | update `resource.queue`, `catalog.owner` | staged deploy    |

Notes:

- Keep old namespace read-only during migration.
- Re-run backfill with pinned `release.version`.

## Script Registry and Promotion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Allow analysts to submit `.sql` and `.dos` while keeping app code minimal and policies
> centralized.

Key takeaways:

- Scripts are immutable artifacts with hashes.
- Promotion gates are policy-driven and environment-specific.
- Pipelines reference scripts by id/path, not inline content.

Model:

- Scripts are immutable artifacts stored in a registry (repo or service).
- Pipelines reference script ids/paths; the script registry stores hashes (`script.hash`) for audit
  and rollback.
- Execution resolves scripts via `SqlExecutor` or `DolphinDbClient` with platform-owned credentials.

## Script Registry Fields - Out-of-Band

| Field           | Type              | Purpose          | Notes                |
| --------------- | ----------------- | ---------------- | -------------------- |
| `script.id`     | str               | Stable reference | Used by pipelines    |
| `script.path`   | str               | Location         | Repo or object store |
| `script.hash`   | str               | Integrity        | Validate at run time |
| `script.owner`  | str               | Ownership        | Audit and review     |
| `script.params` | Dict[str, object] | Inputs schema    | Validate bindings    |
| `script.reads`  | List[str]         | Lineage inputs   | Catalog link         |
| `script.writes` | List[str]         | Lineage outputs  | Catalog link         |

Implementation anchor (minimal):

- `di_effect_data.script_registry` provides `ScriptArtifact`, `ScriptRegistry`, and SHA-256 helpers.

```python
from di_effect_data.script_registry import ScriptArtifact
from di_effect_data.script_registry import ScriptRegistry
from di_effect_data.script_registry import compute_hash_path

artifact = ScriptArtifact(
    script_id="orders_extract",
    path="res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
    hash=compute_hash_path(
        "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1"
    ),
    owner="data-platform",
)
registry = ScriptRegistry([artifact])
```

### Resource Packs (Unified Scripts)

- Scripts live under `resources/packs/<pack>/scripts/...` and are addressed via `res://` URIs.
- Pipelines can reference resource URIs directly (e.g.,
  `res://di-effect/examples/sql/common/examples/quant_scenarios/a_share_daily@v1`).
- The registry at `resources/registry/resources.json` maps URIs to immutable `sha256:` content ids.
- Release locks in `resources/locks/release.lock.json` pin hashes for reproducible runs.
- External or partner packs are added via `resources/pack-sources.toml` or `DI_EFFECT_PACKS_ROOTS`.
  Absolute paths are allowed and preferred for cross-repo integration.

### Promotion Stages - Submit -> Prod

| Stage  | Owner       | Inputs                               | Gates                                                                         | Output        |
| ------ | ----------- | ------------------------------------ | ----------------------------------------------------------------------------- | ------------- |
| Submit | Analyst     | `.sql`/`.dos` + params schema        | lint (SQL/DOS), param schema                                                  | script hash   |
| Review | Platform    | script metadata                      | secret scan, allowed functions, resource limits, lineage map, quality profile | approved tag  |
| Dev    | Developer   | branch or tagged script + dev config | dry-run on sampled data, unit tests                                           | dev results   |
| Test   | QA/Platform | tagged script + test config          | integration, quality, lineage                                                 | promotion tag |
| Prod   | Platform    | promotion tag + prod config          | approvals, SLA checks                                                         | deployment    |

Rules:

- Pin `release.version` and script hashes per release.
- Use YAML or typed config for env-specific `source.*`/`sink.*` and resources.
- Orchestrators deploy immutable tags; rollbacks re-point to the prior release.

Notes:

- Pipeline graph is unchanged across stages; only script tags and config differ.
- Script bodies are versioned; pipeline code never embeds SQL or DOS.
- Execution policies remain adapter-owned.
- `release.version` pins script hashes for deterministic replay.
- Sequence: Submit -> Review -> Dev -> Test -> Prod.

### Script Promotion Flow - Mermaid

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph S1["Submit + Review"]
 direction LR
 A["Analyst Submit"]
 B["Registry lint"]
 A --> B
 end
 subgraph S2["Dev + Test"]
 direction LR
 C["Dev Run Sample"]
 D["Test Run Full"]
 C --> D
 end
 subgraph S3["Release"]
 direction LR
 E["Approve + Tag"]
 F["Prod Deploy"]
 E --> F
 end

 B --> C
 D --> E

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 class A,B,C,D,E,F step
```

Notes:

- The pipeline graph stays unchanged.
- Only script tags and config values move between environments.

### Repo Split and CI Gates

| Repo            | Contents                      | CI Gates                             | Output            |
| --------------- | ----------------------------- | ------------------------------------ | ----------------- |
| `scripts-repo`  | `.sql`, `.dos`, params schema | lint, scan, unit SQL tests           | script tag + hash |
| `pipeline-repo` | DSL code, adapters, policies  | type check, policy lint, integration | pipeline release  |

Directory hints:

```text
scripts-repo/
 sql/
 ddb/
 schemas/
pipeline-repo/
 pipelines/
 adapters/
 policies/
 conf/
```

Notes:

- CI in `pipeline-repo` validates script hashes and required params.
- Prod deploy requires matching script tag and pipeline `release.version`.

## Script Hash Pinning and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Ensure reproducible runs and safe rollback without code drift.

Key takeaways:

- Script hashes are pinned per release.
- Rollbacks are hash-based, not code-based.
- Adapters enforce hash integrity at runtime.

```python
from typing import List, Mapping, Optional, Tuple

from di_effect_compat.attrs import frozen
from typing_extensions import Protocol

from di_effect_data.pipeline.spec.core import PipelineSpec


@frozen(slots=True)
class AdapterContext:
    run_id: Optional[str] = None
    task_id: Optional[str] = None
    schedule_time: Optional[str] = None
    attempt: int = 1
    upstream_tasks: Tuple[str, ...] = ()


class OrchestrationAdapter(Protocol):
    def validate(self, spec: PipelineSpec, strict: bool = True) -> List[str]:
        raise NotImplementedError("OrchestrationAdapter.validate must be implemented")

    def export(
        self, spec: PipelineSpec, context: Optional[AdapterContext] = None
    ) -> Mapping[str, object]:
        raise NotImplementedError("OrchestrationAdapter.export must be implemented")
```

Rules:

- Compute hashes in `scripts-repo` CI and publish with tags.
- `pipeline-repo` references hashes in metadata and rejects mismatches.
- Rollback re-deploys prior `release.version` with pinned hashes.
- Adapters validate hashes before execution; audit logs record script hash and runtime context.

## Script Registry Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Define a minimal API and event surface for script artifacts.

Key takeaways:

- Pipelines store script ids/paths and hashes only.
- Registry controls approval and promotion.
- Events provide auditability.

| Endpoint                    | Method | Purpose               | Fields                                                    |
| --------------------------- | ------ | --------------------- | --------------------------------------------------------- |
| `/script-registry/register` | POST   | Register script       | `script.id`, `script.path`, `script.hash`, `script.owner` |
| `/script-registry/approve`  | POST   | Approve for promotion | `script.id`, `approver`, `tag`                            |
| `/script-registry/metadata` | GET    | Fetch metadata        | `script.id` -> metadata                                   |
| `/script-registry/resolve`  | GET    | Resolve content       | `script.id` -> path/hash                                  |

Events:

- `script.registered`, `script.approved`, `script.promoted`

Notes:

- The registry can be a repo + CI or a service.
- Pipelines store only script id/path and hash.
- Content access is gated by ACL.

## Integration Rollout Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Provide a short, repeatable rollout path for new integrations.

| Step | Action                                    | Evidence                     | Owner            |
| ---- | ----------------------------------------- | ---------------------------- | ---------------- |
| 1    | register dataset + schema                 | catalog entry visible        | platform         |
| 2    | enable lineage emit                       | lineage graph renders        | platform         |
| 3    | enable quality checks + thresholds        | quality report pass          | data owner       |
| 4    | validate audit sink + access controls     | audit events received        | governance       |
| 5    | set SLOs (`obs.*`, `sla.*`)               | dashboard green              | platform         |
| 6    | run PIT/backfill replay (if applicable)   | replay diff within threshold | ops              |
| 7    | promote to prod (release + rollback plan) | release record in registry   | platform + owner |

Notes:

- Use Integration Acceptance Checklist (Minimum) as the acceptance checklist (see
  [Integration Acceptance Checklist
  (Minimum)](../../90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)).
- Reference [Data Platform - Integration Recommendations](../../12_INTEGRATION_RECOMMENDATIONS.md)
  for landing
  templates.
- Use Canary and Rollback Template (Minimal) for canary/rollback template (see
  [Canary and Rollback Template
  (Minimal)](../../90_APPENDIX/24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md)).

## RACI - Registry, Orchestration, Runtime

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](../01_PLATFORM_BASELINE.md)

> **Goal**: Clarify ownership across submission, promotion, and execution.

Key takeaways:

- Analysts own scripts; developers own orchestration.
- Platform owns approval and environment policy.
- Runtime executes with service accounts.

| Activity               | Analyst | Developer | Platform | Runtime |
| ---------------------- | ------- | --------- | -------- | ------- |
| Script authoring       | R/A     | -         | -        | -       |
| Script approval        | -       | -         | R/A      | -       |
| Pipeline orchestration | -       | R/A       | C        | -       |
| Env config             | -       | C         | R/A      | -       |
| Execution              | -       | -         | C        | R/A     |
| Audit export           | -       | C         | R/A      | R       |

Notes:

- R = Responsible.
- A = Accountable.
- C = Consulted.

## Data Platform - Operations Runbook - Platform Baseline

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](01_PLATFORM_BASELINE/01_CONTENTS.md)
- [Platform KPIs and SLOs](01_PLATFORM_BASELINE/02_PLATFORM_KPIS_AND_SLOS.md)
- [SLI/SLA Dashboard Template
  (Minimal)](01_PLATFORM_BASELINE/03_SLI_SLA_DASHBOARD_TEMPLATE_MINIMAL.md)
- [Tier-Based Overrides (Minimal)](01_PLATFORM_BASELINE/04_TIER_BASED_OVERRIDES_MINIMAL.md)
- [Unified Resource Policy - Compute +
  IO](01_PLATFORM_BASELINE/05_UNIFIED_RESOURCE_POLICY_COMPUTE_IO.md)
- [Workload Classification and Scheduling
  (Minimal)](01_PLATFORM_BASELINE/06_WORKLOAD_CLASSIFICATION_AND_SCHEDULING_MINIMAL.md)
- [Tenant Migration and Merge](01_PLATFORM_BASELINE/07_TENANT_MIGRATION_AND_MERGE.md)
- [Script Registry and Promotion](01_PLATFORM_BASELINE/08_SCRIPT_REGISTRY_AND_PROMOTION.md)
- [Script Hash Pinning and Rollback](01_PLATFORM_BASELINE/09_SCRIPT_HASH_PINNING_AND_ROLLBACK.md)
- [Script Registry Contract - Minimal](01_PLATFORM_BASELINE/10_SCRIPT_REGISTRY_CONTRACT_MINIMAL.md)
- [Integration Rollout Runbook
  (Minimal)](01_PLATFORM_BASELINE/11_INTEGRATION_ROLLOUT_RUNBOOK_MINIMAL.md)
- [RACI - Registry, Orchestration,
  Runtime](01_PLATFORM_BASELINE/12_RACI_REGISTRY_ORCHESTRATION_RUNTIME.md)

For cross-links and navigation, use the section index above.

## Data Platform - Operations Runbook - Performance and Backfill

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Performance and Robustness](#performance-and-robustness)
- [Connection Pool, Parallelism, and Resource
  Management](#connection-pool-parallelism-and-resource-management)
- [Backfill, Partitioning, Checkpoint, Retry](#backfill-partitioning-checkpoint-retry)


## Performance and Robustness

> **Goal**: Maximize CPython efficiency without hiding boundaries.

Key takeaways:

- Cache and compilation reduce overhead.
- Async is opt-in and deterministic in sync paths.
- Specs are immutable for reproducibility.

Principles:

- Compiled execution plans + core caching (ADR-013/016).
- Thin adapters without hot-path reflection.
- AsyncInjector for I/O concurrency with deterministic sync path.
- Step retries/timeouts for recovery.
- Preserve Result boundaries.
- Immutable specs for stable cache keys and reproducibility.


## Connection Pool, Parallelism, and Resource Management

> **Goal**: Provide predictable resource usage and safe parallelism.

Key takeaways:

- Pools are provider-managed, not step-managed.
- `resource.*` metadata drives concurrency.
- Parallelism is explicit at each layer.

Notes:

- Pooling is configured in DI providers, not pipeline code.
- Adapters consume pooled clients and expose only `source.*` and `sink.*` metadata.
- Redis pool settings apply to Redis-protocol engines (for example, Dragonfly) when metadata/URIs
  still use `redis`.

| Resource    | Provider Config                  | Notes                                 |
| ----------- | -------------------------------- | ------------------------------------- |
| RDBMS       | `pool.size`, `pool.timeout_s`    | Reuse across steps via Injector scope |
| DolphinDB   | `pool.size`, `pool.keepalive_s`  | Session reuse                         |
| Redis/Kafka | `pool.size`, `pool.max_inflight` | Backpressure controls                 |

Rules:

- Pool lifetime follows scope (process or request).
- Do not create pools in steps; steps receive clients from DI.
- Record pool metrics (`obs.*`) and enforce `resource.concurrency`.
- Pooling lives in adapters/providers to keep core dependency-free.

Parallelism levels:

| Level            | Purpose                             | Notes             |
| ---------------- | ----------------------------------- | ----------------- |
| Graph-level      | orchestrator runs independent steps | scheduler-managed |
| Dependency-level | deterministic DI in sync            | ADR-014           |
| I/O-level        | AsyncInjector overlaps I/O          | ADR-010           |
| Compute-level    | Dask/Ray for heavy workloads        | distributed       |

Notes:

- Use Dask/Ray for CPU-bound fan-out.
- Keep shared resources isolated with scopes or external locks.
- Avoid implicit parallelism in the sync Injector.


## Backfill, Partitioning, Checkpoint, Retry

> **Goal**: Deterministic replay with explicit state and idempotency.

Backfill policy fields:

Defaults:

- `step='1d'`
- `mode='reprocess'`

| Field                   | Meaning                         | Notes                            |
| ----------------------- | ------------------------------- | -------------------------------- |
| `backfill.window`       | time range `start/end`          | store in `PipelineSpec.metadata` |
| `backfill.event_window` | event-time window               | event-driven replay              |
| `backfill.max_runs`     | cap                             | limits fan-out                   |
| `backfill.dedup_key`    | event id key                    | dedup                            |
| `backfill.late_policy`  | `drop`/`reprocess`/`quarantine` | guardrail                        |

Guardrails:

- Require idempotent sinks and checkpointed sources.
- Enforce `resource.concurrency`.
- Use `event_run_key` to avoid duplicates.
- Map to Airflow catchup, Dagster partitions, Prefect deployments, or DolphinScheduler complement.

Batch/stream unification (minimal):

| Mode        | Checkpoint          | Backfill                | Notes               |
| ----------- | ------------------- | ----------------------- | ------------------- |
| Batch       | partition watermark | `backfill.window`       | replay by partition |
| Micro-batch | offset + partition  | `backfill.event_window` | short windows       |
| Streaming   | offset only         | `backfill.event_window` | no full replay      |

Cross-mode validation (minimal):

| Check        | Batch           | Stream          | Pass  |
| ------------ | --------------- | --------------- | ----- |
| Window count | snapshot        | offset range    | match |
| Checksum     | window hash     | window hash     | match |
| Gap          | `pit.gap.count` | `pit.gap.count` | 0     |

Backfill adapter mapping:

| Orchestrator     | Mapping                                                                                                                                                            | Notes                                          |
| ---------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------- |
| Airflow          | `catchup=True` when `backfill.window`/`event_window`; `max_active_runs` from `backfill.max_runs`; `pool`/`pool_slots` from `resource.queue`/`resource.concurrency` | pools limit fan-out                            |
| Dagster          | `DailyPartitionsDefinition(start_date, end_date)` from `backfill.window`                                                                                           | partitions                                     |
| Prefect          | pass `backfill.*` as deployment parameters; create flow run with tag `backfill`                                                                                    | `get_client().create_flow_run_from_deployment` |
| DolphinScheduler | complement run with `processDefinitionCode`; `startParams=backfill.window`; `triggerType='complement'`; `maxRunning` from `backfill.max_runs`                      | version-specific                               |

### Replay/Patch/Revise Job Report Template (Minimal)

> **Goal**: Standardize replay, patch, and revision job evidence.

Job types:

| Type   | Trigger              | Goal               | Resource pool |
| ------ | -------------------- | ------------------ | ------------- |
| replay | historical recompute | window consistency | batch         |
| patch  | late-event repair    | L1/L2 correction   | patch         |
| revise | logic change         | versioned outputs  | batch         |

Required fields (minimum):

- `run_id`, `dataset_id`, `window_start`, `window_end`
- `job_type`, `priority`, `dry_run`, `approval_id`
- `target_schema`, `target_version`, `result_uri`

Report payload (example):

```json
{
  "run_id": "replay_20260210_001",
  "dataset_id": "ds://market/minute_rt",
  "window": {"start": "2026-02-01", "end": "2026-02-07"},
  "rows_in": 120000000,
  "rows_out": 119998000,
  "pit_gap_count": 0,
  "quality_pass": true,
  "diff_count": 12,
  "checksum": "md5:xxxx",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- Replay/patch jobs must not use the L1 hot path pool.
- Revision jobs keep old versions until rollback windows close.

Partitioning + checkpoint:

| Spec             | Fields                                           | Notes                                                                                                                                               |
| ---------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------- |
| `PartitionSpec`  | `key`, `granularity`, `mode='batch'`, `timezone` | Airflow data intervals, Dagster partitions, Prefect schedules; streaming uses windowed partitions with watermarks; store in `PipelineSpec.metadata` |
| `CheckpointSpec` | `key`, `store`, `interval`, `metadata`           | store in Redis/PostgreSQL/object storage; streaming uses watermarks/offsets; attach in `StepSpec.metadata`                                          |

Contract:

- `load(key)`
- `save(key, value)`

Rules:

- Task retries are local; pipeline re-runs are global.
- Exactly-once is a boundary contract, not a default guarantee.
- Idempotency key format: `run_id:step_name:partition`.
- Use upserts/dedup at storage boundaries.
- For Kafka/RabbitMQ, commit offsets only after durable writes.

### Capacity Estimation (Minimal)

- Storage capacity = daily rows *row size* retention days * replica count.
- Hot memory = hot partition data size * hot access ratio.
- Compute = peak QPS * avg latency / target concurrency.

### Multi-Tenant Cost Allocation and Capacity Forecast (Minimal)

> **Goal**: Keep cost attribution and forecasting consistent across tenants.

Suggested billing tags (not policy keys):

- `tenant_id`, `cost_center`, `workload_type`, `dataset.tier`

Allocation formulas (illustrative):

- `compute_cost = cpu_core_hours * price_cpu + mem_gb_hours * price_mem`
- `storage_cost = hot_gb_month * price_hot + cold_gb_month * price_cold`
- `network_cost = egress_gb * price_egress`

Capacity forecast (illustrative):

- `daily_ingest_gb = rows_per_day * avg_row_bytes / 1e9`
- `storage_gb = daily_ingest_gb * retention_days * replica_factor / compression_ratio`
- `peak_write_mb_s = peak_rows_s * avg_row_bytes / 1e6`

Notes:

- L1 hot path resources are billed separately; avoid shared pools with research.
- Include 20-30% headroom for peak volatility windows.

### Partition and Index Tuning (Minimal)

- Partition core time-series tables by `date` + `sym` (or equivalent key).
- Size hash buckets roughly proportional to data nodes to avoid skew.
- For TSDB, set `sortKey` (or equivalent) to match primary query filters.
- Avoid excessive micro-partitions; target stable partition sizes.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Governance and
  Compliance](../03_GOVERNANCE_COMPLIANCE.md)

- [Other Focus Areas - Governance and Compliance](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

## Data Contract and Change Governance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Prevent silent breakage across producers and consumers.

Key takeaways:

- Contract changes are versioned and audited.
- Compatibility rules are enforced in CI and at run time.

| Aspect     | Policy                  | Metadata keys                            | Notes                                             |
| ---------- | ----------------------- | ---------------------------------------- | ------------------------------------------------- |
| Schema     | version + compatibility | `schema.version`, `schema.compatibility` | backward/forward rules                            |
| Validation | gate on release         | `quality.checks`, `quality.profile`      | fail fast in prod                                 |
| Ownership  | accountable owner       | `catalog.owner`, `ownership.team`        | routed alerts                                     |
| Release    | immutable tags          | `release.version`                        | deterministic rollback; script hash from registry |

Change workflow:

1. Propose new `schema.version` and compatibility.
1. Run shadow validation in test.
1. Promote with `release.version` pinned.
1. Deprecate old version after TTL.

Compatibility rules (minimal):

| Change type   | Allowed | Gate              | Notes                  |
| ------------- | ------- | ----------------- | ---------------------- |
| Add column    | yes     | shadow validation | default value required |
| Remove column | no      | block             | requires new version   |
| Type widen    | yes     | canary            | backward compatible    |
| Type narrow   | no      | block             | breaking change        |

## Dataset Identity and Rename Policy (Minimal)

Key takeaways:

- Dataset identity is stable; names can change only via aliases.
- Renames are governance events and require lineage and impact updates.

Rules (minimal):

| Case            | Rule                                   | Evidence                       | Notes                       |
| --------------- | -------------------------------------- | ------------------------------ | --------------------------- |
| Rename          | keep stable dataset id; add alias      | impact report + lineage update | dual publish for TTL window |
| Merge/split     | create new dataset ids                 | impact report + migration plan | old ids deprecated          |
| Namespace clash | resolve by namespace, no global rename | catalog owner approval         | avoids hidden collisions    |

Notes:

- Aliases live in the catalog layer, not in pipeline code.
- Renames must update the data map and downstream ownership records.

## Contract Change Flow - Approval -> Canary -> Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide a safe path for schema evolution.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Owner["Owner"]
 direction LR
 A["Propose Schema"]
 E["Revise Change"]
 end
 subgraph Platform["Platform/CI"]
 direction LR
 B["Shadow Validate"]
 C{Compat Check}
 end
 subgraph Runtime["Runtime"]
 direction LR
 D["Canary Run"]
 F["Monitor Signals"]
 G{Stable}
 H["Promote Release"]
 I["Rollback Version"]
 end

 A --> B --> C
 C -->|Pass| D
 C -->|Fail| E
 E --> A
 D --> F --> G
 G -->|Yes| H
 G -->|No| I

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,F,H,I,E step
 class C,G decision
```

Notes:

- Canary uses a bounded window and pinned `release.version`.
- Rollback re-pins to prior `schema.version` and the script registry hash (`script.hash`).

## Contract Test Suite and CI Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Validate schema, quality, and SLA before promotion.

Key takeaways:

- CI gates run on every contract change.
- Gold datasets fail fast on quality or SLA breaches.
- Evidence is stored alongside the data map snapshot.

| Test     | Scope                  | Output                | Gate                     |
| -------- | ---------------------- | --------------------- | ------------------------ |
| Schema   | compatibility + diff   | `schema_diff.json`    | block breaking changes   |
| Quality  | row/null/unique checks | `quality_report.json` | block on failure         |
| SLA      | freshness + latency    | `sla_metrics.csv`     | block on hot-path breach |
| Contract | API + field contract   | `contract_check.md`   | warn or block by tier    |

Notes:

- Bind results to `release.version` and `schema.version`.
- Store artifacts in the audit sink for traceability.

## End-to-End Reconciliation and Acceptance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Confirm data correctness after changes or recovery.

| Check       | Signal             | Tool            | Pass criteria    |
| ----------- | ------------------ | --------------- | ---------------- |
| Row count   | `data.volume.rows` | hooks + audit   | within bounds    |
| Checksums   | hash comparison    | snapshot diff   | match for window |
| As-of joins | PIT join counts    | query           | expected range   |
| Quality     | `quality.pass`     | quality adapter | true             |

Notes:

- Use the same `backfill.window` when reconciling.
- Record acceptance in audit logs.

Reconciliation strategy (minimal):

| Step    | Method                | Output          |
| ------- | --------------------- | --------------- |
| Profile | count + min/max       | baseline stats  |
| Hash    | checksum by partition | drift signal    |
| Join    | PIT as-of join        | integrity check |
| Diff    | sample + full         | report          |

Tolerance policy:

- `obs.volume.min/max` defines allowable row count delta.
- Checksum mismatch triggers a replay for the same window.
- Sample diff > threshold requires full diff.

## Quality Gate Checklist (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Standardize quality checks before promotion.

| Check          | Purpose                   | Failure action    |
| -------------- | ------------------------- | ----------------- |
| schema/version | enforce schema match      | block release     |
| row_count      | detect volume drift       | quarantine window |
| null_ratio     | guard critical fields     | warn or block     |
| key_uniqueness | enforce PK integrity      | block release     |
| time_order     | enforce time monotonicity | replay window     |
| pit_gap        | detect PIT gaps           | freeze + backfill |

Notes:

- Gold datasets default to strict mode; Silver/Bronze may warn.
- Sync results to the data map health snapshot.

## Reconciliation Pipeline (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Validate consistency across raw, clean, feature, and serving layers.

Scope (minimum):

- raw vs clean vs feature vs serving
- realtime vs replay (batch/stream parity)
- PIT vs base (as-of correctness)

Checks (example):

| Check            | Granularity | Pass threshold |
| ---------------- | ----------- | -------------- |
| `row_count_diff` | date+sym    | \<= 0.1%       |
| `checksum_diff`  | date        | 0              |
| `quantile_diff`  | date+sym    | \<= 0.5%       |

Notes:

- Write results to `quality_report.json` and data map snapshots.
- Failures route to replay + quarantine.

Report template (fields):

- `window`, `partition.key`, `partition.value`
- `row_count`, `row_delta_pct`
- `checksum_match`, `sample_mismatch_pct`
- `quality.pass`, `lineage.emitted`

Notes:

- Store reports in audit sink and catalog metadata.
- Use the same `release.version` as the recovery run.

## Security and Compliance Baseline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide minimum viable security posture.

| Control   | Mechanism                               | Evidence          |
| --------- | --------------------------------------- | ----------------- |
| Secrets   | vault + rotation                        | audit log entries |
| PII       | `governance.classification` + redaction | redaction reports |
| Access    | RBAC/ABAC                               | access reports    |
| Retention | `lifecycle.*`                           | archive logs      |

Notes:

- Never log raw PII; enforce `governance.redact_keys`.
- Audit logs are append-only.

Security baseline (minimal):

| Area    | Requirement          | Evidence           |
| ------- | -------------------- | ------------------ |
| Secrets | rotate every 90 days | rotation audit log |
| PII     | classify + redact    | redaction report   |
| Access  | least privilege      | access review      |
| Audit   | retain >= 365 days   | retention policy   |

Policy hooks:

- Block deployment if `governance.classification` is missing.
- Warn if `audit.sink` not configured in prod.
- Redaction required for `pii` or `confidential` tiers.

## Data Export Compliance Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Control external data exports with a consistent audit trail.

Minimum controls:

- Enforce `governance.classification` for export eligibility.
- Require approval and masking policy version.
- Record export events with `result_uri` and checksum.

Export event payload (example):

```json
{
  "event_type": "data_export",
  "dataset_id": "ds://fundamental/finance_quarterly",
  "owner": "team:data",
  "classification": "confidential",
  "mask_policy": "v2.1",
  "approved_by": "owner:security",
  "result_uri": "oss://export/finance_20260210",
  "ts": "2026-02-10T12:00:00Z"
}
```

Notes:

- External exports must be tied to approval events.
- Attach checksum and snapshot version when possible.

## Data Retention, Deletion, and Legal Hold (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Ensure deletion is approved, auditable, and blocked by legal hold.

Lifecycle states (minimal):

| State         | Trigger            | Allowed actions | Evidence            |
| ------------- | ------------------ | --------------- | ------------------- |
| active        | normal production  | read/write      | catalog record      |
| archived      | retention reached  | read-only       | archive log         |
| legal_hold    | compliance request | read-only       | legal hold ticket   |
| purge_pending | approvals complete | read-only       | delete approval     |
| purged        | purge executed     | no access       | `purge_report.json` |

Deletion flow:

1. Submit delete request + approvals.
1. Check `governance.legal_hold` + downstream dependencies.
1. Execute purge and generate `purge_report.json`.
1. Update data map + emit audit event.

Notes:

- `lifecycle.retention_days` defines when archival begins.
- Legal hold overrides all purge requests.

## Data Leak and Compliance Incident Response (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Contain data leaks and preserve audit evidence.

| Stage     | Action                             | Evidence              |
| --------- | ---------------------------------- | --------------------- |
| Detect    | DLP/audit alert                    | incident ticket       |
| Contain   | revoke tokens + quarantine exports | `access.revoke` event |
| Notify    | compliance + stakeholders          | comms log             |
| Remediate | rotate secrets + patch             | change record         |

Notes:

- Link incidents to `export_event` and `audit_event` ids.
- Use the incident template for postmortem and follow-ups.

## Credential Lifecycle Management (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Rotate credentials, enforce least privilege, and keep audit trails.

Key takeaways:

- Issue credentials through a central service, not manual sharing.
- Rotate every 90 days or on incident response.
- Record all changes in audit logs.

| Field           | Description           |
| --------------- | --------------------- |
| `credential_id` | unique id             |
| `subject`       | user/service identity |
| `issued_at`     | issue time (UTC)      |
| `expires_at`    | planned rotation      |
| `revoked_at`    | revoke time           |

Notes:

- Production credentials are never shared across teams.
- Bind credentials to `tenant_id` and `ownership.team`.

## Break-Glass Access (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Allow emergency access without losing auditability.

| Step    | Action                        | Evidence               |
| ------- | ----------------------------- | ---------------------- |
| Request | open incident + justification | `incident_id`          |
| Grant   | time-boxed minimal role       | `access.granted` event |
| Revoke  | auto-revoke at expiry         | `access.revoked` event |
| Review  | postmortem + follow-up        | review record          |

Notes:

- Full-access grants must trigger immediate alerts.
- Always attach `incident_id` to audit events.

## Compliance Evidence Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide a minimum evidence set for audits.

Checklist:

- Data classification registry entries for all datasets.
- Access logs for last 12 months.
- Audit sink health (`audit.degraded=0` in prod).
- Retention and deletion logs.

Notes:

- Evidence should be stored in immutable storage.
- Export in CSV or JSON for audit requests.

## Access Review - Minimal Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Provide a lightweight, repeatable access review format.

Required fields (minimal):

- review window (start/end)
- reviewers (owner + governance)
- datasets in scope
- roles and grants
- exceptions and expirations
- decision + follow-up actions

Template: see Access Review Template (Minimal) (Access Review Template) in
[Access Review Template (Minimal)](../../../90_APPENDIX/17_ACCESS_REVIEW_TEMPLATE_MINIMAL.md).

## Governance Access Flow

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Ensure access, redaction, and audit are applied consistently.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Requester["Requester"]
 direction LR
 A["Access Request"]
 end
 subgraph Governance["Governance"]
 direction LR
 B["RBAC/ABAC Check"]
 C{Allowed}
 D["Deny Log"]
 end
 subgraph Platform["Platform"]
 direction LR
 E["Classify Data"]
 F["Redact Keys"]
 G["Grant Access"]
 H["Audit Event"]
 end

 A --> B --> C
 C -->|No| D
 C -->|Yes| E --> F --> G --> H

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,E,F,G,H step
 class C decision
```

Access gates (minimal):

| Gate           | Policy                      | Signal            | Action     |
| -------------- | --------------------------- | ----------------- | ---------- |
| Role           | `ownership.team` + RBAC     | access report     | allow/deny |
| Classification | `governance.classification` | audit event       | redact     |
| Lineage        | `lineage.emit`              | `lineage.emitted` | register   |
| Audit          | `audit.sink`                | audit event       | record     |

Role visibility (minimal):

| Role      | See scripts | See logic | See orchestration |
| --------- | ----------- | --------- | ----------------- |
| Analyst   | yes         | yes       | no                |
| Developer | no          | no        | yes               |
| Owner     | yes         | yes       | yes               |
| Admin     | yes         | yes       | yes               |

Approval automation (minimal):

| Step      | Trigger           | Event                            | Owner     |
| --------- | ----------------- | -------------------------------- | --------- |
| Request   | user submits      | `access.requested`               | requester |
| Decision  | policy engine     | `access.granted`/`access.denied` | security  |
| Provision | provisioning hook | `access.provisioned`             | platform  |
| Audit     | emit event        | `access.audited`                 | platform  |

Field-level redaction (minimal):

| Classification | Policy | Example                | Notes                    |
| -------------- | ------ | ---------------------- | ------------------------ |
| `pii`          | mask   | email -> e\*\*\*@x.com | reversible only in vault |
| `confidential` | hash   | id -> sha256           | keep joinable            |
| `public`       | none   | n/a                    | no redaction             |

Audit event payload (minimal):

```json
{
  "event": "access.granted",
  "actor": "user:alice",
  "resource": "dataset:orders",
  "classification": "pii",
  "redact_keys": ["email", "ssn"],
  "run_id": "run_20250101_01",
  "env": "prod",
  "timestamp": "2026-01-27T00:00:00Z"
}
```

Audit event catalog (minimal):

| Event                 | When            | Key fields      |
| --------------------- | --------------- | --------------- |
| `access.requested`    | before approval | actor, resource |
| `access.granted`      | after approval  | actor, resource |
| `access.denied`       | deny            | actor, reason   |
| `lineage.emitted`     | post-run        | inputs, outputs |
| `quality.failed`      | check fail      | checks, window  |
| `checkpoint.advanced` | after write     | checkpoint.key  |
| `backfill.started`    | replay          | window, run_id  |
| `backfill.completed`  | replay done     | window, status  |
| `release.promoted`    | prod promote    | release.version |
| `release.rolled_back` | rollback        | release.version |

Audit payload required fields:

| Field       | Type | Purpose    | Notes            |
| ----------- | ---- | ---------- | ---------------- |
| `event`     | str  | event name | from catalog     |
| `timestamp` | str  | UTC time   | ISO-8601         |
| `actor`     | str  | identity   | user/service     |
| `resource`  | str  | target     | dataset/pipeline |
| `run_id`    | str  | trace id   | correlate        |
| `env`       | str  | stage      | dev/test/prod    |

Audit optional fields:

| Field             | Type | Purpose     | Notes        |
| ----------------- | ---- | ----------- | ------------ |
| `latency_ms`      | int  | performance | p95          |
| `row_count`       | int  | volume      | partition    |
| `checksum`        | str  | integrity   | window hash  |
| `quality.profile` | str  | policy      | profile name |
| `lineage.emitted` | bool | lineage     | emitted      |

Retention and archival (minimal):

| Item        | Policy      | Key                        | Action              |
| ----------- | ----------- | -------------------------- | ------------------- |
| Audit logs  | >= 365 days | `lifecycle.retention_days` | archive then delete |
| Lineage     | >= 365 days | `lifecycle.retention_days` | archive             |
| Checkpoints | >= 90 days  | `lifecycle.retention_days` | prune               |

Audit retention flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Ingest["Audit Sink"]
 direction LR
 A["Audit Event"]
 B["Append Store"]
 end
 subgraph Retain["Retention"]
 direction LR
 C["Retention Window"]
 D{Expire}
 end
 subgraph Archive["Archive"]
 direction LR
 E["Archive Storage"]
 F["Delete Primary"]
 end

 A --> B --> C --> D
 D -->|No| C
 D -->|Yes| E --> F

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
class A,B,C,E,F step
class D decision
```

## Cross-Team Sharing Agreement (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Governance and
  Compliance](../02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

> **Goal**: Define shared responsibility and support expectations.

Agreement fields (minimal):

| Field     | Description                   |
| --------- | ----------------------------- |
| `scope`   | shared datasets and use cases |
| `sla`     | targets + exceptions          |
| `cost`    | allocation and chargeback     |
| `support` | support window + on-call      |
| `exit`    | deprecation and offboarding   |

Notes:

- Attach agreements to `dataset_id` and `tenant_id`.
- Breaches trigger tier downgrade or access suspension.

## Other Focus Areas - Governance and Compliance

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Governance and
  Compliance](../03_GOVERNANCE_COMPLIANCE.md)

## Section Index

This document is split into focused sections:

- [Data Contract and Change
  Governance](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/01_1_DATA_CONTRACT_AND_CHANGE_GOVERNANCE.md)
- [Contract Change Flow - Approval -> Canary ->
  Rollback](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/02_2_CONTRACT_CHANGE_FLOW_APPROVAL_CANARY_ROLLBACK.md)
- [Contract Test Suite and CI Gate
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/03_2_1_CONTRACT_TEST_SUITE_AND_CI_GATE_MINIMAL.md)
- [End-to-End Reconciliation and
  Acceptance](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/04_3_END_TO_END_RECONCILIATION_AND_ACCEPTANCE.md)
- [Quality Gate Checklist
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/05_3_1_QUALITY_GATE_CHECKLIST_MINIMAL.md)
- [Reconciliation Pipeline
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/06_3_2_RECONCILIATION_PIPELINE_MINIMAL.md)
- [Security and Compliance
  Baseline](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/07_4_SECURITY_AND_COMPLIANCE_BASELINE.md)
- [Data Export Compliance Gate
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/08_4_1_DATA_EXPORT_COMPLIANCE_GATE_MINIMAL.md)
- [Data Retention, Deletion, and Legal Hold
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/09_4_2_DATA_RETENTION_DELETION_AND_LEGAL_HOLD_MINIMAL.md)
- [Data Leak and Compliance Incident Response
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/10_4_3_DATA_LEAK_AND_COMPLIANCE_INCIDENT_RESPONSE_MINIMAL.md)
- [Credential Lifecycle Management
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/11_4_4_CREDENTIAL_LIFECYCLE_MANAGEMENT_MINIMAL.md)
- [Break-Glass Access
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/12_4_5_BREAK_GLASS_ACCESS_MINIMAL.md)
- [Compliance Evidence
  Checklist](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/13_5_COMPLIANCE_EVIDENCE_CHECKLIST.md)
- [Access Review - Minimal
  Template](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/14_5_1_ACCESS_REVIEW_MINIMAL_TEMPLATE.md)
- [Governance Access
  Flow](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/15_6_GOVERNANCE_ACCESS_FLOW.md)
- [Cross-Team Sharing Agreement
  (Minimal)](02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE/16_6_1_CROSS_TEAM_SHARING_AGREEMENT_MINIMAL.md)

For cross-links and navigation, use the section index above.

## Data Platform - Operations Runbook - Governance and Compliance

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](03_GOVERNANCE_COMPLIANCE/01_CONTENTS.md)
- [Other Focus Areas - Governance and
  Compliance](03_GOVERNANCE_COMPLIANCE/02_OTHER_FOCUS_AREAS_GOVERNANCE_AND_COMPLIANCE.md)

For cross-links and navigation, use the section index above.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Reliability and
  Integration](../04_RELIABILITY_INTEGRATION.md)

- [Other Focus Areas - Reliability and
  Integration](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

- [Data Map Operations - Refresh, Gap Detection, Ownership
  Sync](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/35_DATA_MAP_OPERATIONS_REFRESH_GAP_DETECTION_OWNERSHIP_SYNC.md)

## Automated Regression and Replay Testing

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Catch regressions before production runs.

| Test type      | Scope             | Trigger      | Output      |
| -------------- | ----------------- | ------------ | ----------- |
| Contract tests | schema + checks   | PR / release | pass/fail   |
| Replay tests   | `backfill.window` | nightly      | diff report |
| Lineage diff   | inputs/outputs    | release      | graph diff  |

Notes:

- Replays must pin `release.version`.
- Use deterministic seeds and fixed windows.

Replay testing profile:

| Profile | Window      | Scope | Output            |
| ------- | ----------- | ----- | ----------------- |
| Nightly | 24 hours    | full  | diff report       |
| Release | full window | full  | acceptance report |

Notes:

- Replay configs use policy registry (`di_effect_data/pkgdata/policy/registry.toml`) keys (SSOT); Policy
  DSL - Metadata Keys is the documentation mirror (see
  [Policy DSL - Metadata Keys](../../../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md)).

Required artifacts:

- replay config (window + params)
- expected metrics (`quality.pass`, `data.volume.rows`)
- diff report stored in audit sink

Notes:

- If replay diff exceeds threshold, block promotion.
- Always include `release.version` plus the script registry hash (`script.hash`) when available.

## Alerting Strategy and Tiering

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Reduce noise while keeping incidents actionable.

| Severity | Signal                 | Action          | TTL       |
| -------- | ---------------------- | --------------- | --------- |
| P1       | `pit.gap.count` > 0    | page + freeze   | immediate |
| P2       | `data.cdc.lag_s` > SLA | ticket + replay | 1 hour    |
| P3       | `quality.pass` warn    | notify owner    | 1 day     |

Notes:

- Include `release.version` and `ownership.team` in alerts.
- Suppress duplicates within the same window.

Alerting hygiene:

- Use a 10-15 min debounce window for flapping signals.
- Page only on P1/P2; P3 is async.
- Auto-close alerts when `pit.gap.count` is 0 for the window.

Escalation rules:

- P1: page SRE immediately, freeze compaction, open incident.
- P2: notify platform + schedule replay.
- P3: notify owner, track in weekly report.

Data map alert thresholds:

| Severity | Signal                   | Threshold | Action          | Notes                   |
| -------- | ------------------------ | --------- | --------------- | ----------------------- |
| P1       | `lineage.coverage_pct`   | < 0.95    | page + freeze   | gold tier only          |
| P1       | `lineage.gap.count`      | > 0       | page + replay   | break in expected edges |
| P2       | `lineage.refresh.lag_s`  | > SLA     | ticket + resync | refresh cadence breach  |
| P2       | `catalog.refresh.lag_s`  | > SLA     | ticket + resync | metadata staleness      |
| P3       | `data.map.index.lag_s`   | > SLA     | notify owner    | search/index lag        |
| P3       | `data.map.ui.error_rate` | > 1%      | notify owner    | UI reliability          |

## Integration Go-Live Checklist (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a minimal, repeatable go-live path for integrations.

| Step | Action                                  | Evidence                     |
| ---- | --------------------------------------- | ---------------------------- |
| 1    | register catalog + schema               | catalog entry visible        |
| 2    | enable lineage emit                     | lineage graph renders        |
| 3    | enable quality checks + thresholds      | quality report pass          |
| 4    | validate audit sink + access controls   | audit events received        |
| 5    | set SLOs (`obs.*`, `sla.*`)             | dashboard green              |
| 6    | run PIT/backfill replay (if applicable) | replay diff within threshold |

Notes:

- Use Integration Acceptance Checklist (Minimum) for minimum acceptance evidence (see
  [Integration Acceptance Checklist
  (Minimum)](../../../90_APPENDIX/19_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)).
- Use Signal Dictionary (Minimal) for signal dictionary (see
  [Signal Dictionary (Minimal)](../../../90_APPENDIX/20_SIGNAL_DICTIONARY_MINIMAL.md)).
- Keep a rollback plan and a single owner (`ownership.team`).
- Use Canary and Rollback Template (Minimal) for canary/rollback template (see
  [Canary and Rollback Template
  (Minimal)](../../../90_APPENDIX/24_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md)).

## Canary and Rollback Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a safe release pattern without heavyweight machinery.

| Phase    | Action                             | Success signal                    | Rollback trigger            |
| -------- | ---------------------------------- | --------------------------------- | --------------------------- |
| Canary   | route 5-10% of runs to new release | `quality.pass` + stable freshness | `quality.pass=false` or lag |
| Observe  | watch 1-3 cycles (per SLA)         | no drift in volume/latency        | `data.cdc.lag_s` > SLA      |
| Promote  | increase to 100%                   | SLO dashboards green              | any P1/P2 alert             |
| Rollback | restore prior `release.version`    | diff within threshold             | repeated failures           |

Notes:

- Keep canary duration aligned with `obs.freshness_sla_s`.
- Always retain prior script hashes for immediate rollback.
- Record canary decisions in the audit sink.

## Production Change Gate (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a unified gate template for production changes.

Key takeaways:

- Use the same gate for pipeline changes and new dataset releases.
- Store gate evidence in the audit sink.
- Keep gate thresholds aligned with the hot path SLA runbook.

| Gate           | Minimum requirement                | Audit fields                             |
| -------------- | ---------------------------------- | ---------------------------------------- |
| Change request | impact assessment + replay window  | `release.version`, `ownership.team`      |
| Canary         | 5-10% traffic or 1-2 trading days  | `canary.percent`, `canary.window`        |
| Gate pass      | `quality.pass=true` + SLA met      | `obs.freshness_sla_s`, `quality.profile` |
| Rollback       | trigger condition + target version | `rollback.trigger`, `rollback.target`    |

Notes:

- High-impact changes must attach lineage diff and impact radius.
- Keep gate policy consistent with the hot path runbook.

## Change Impact Analysis (Minimal)

> **Goal**: Make change radius explicit before promotion.

Minimum fields:

| Field           | Description                     |
| --------------- | ------------------------------- |
| `dataset_id`    | primary change target           |
| `impact_radius` | downstream datasets + consumers |
| `lineage.diff`  | before/after lineage snapshot   |
| `sla_impact`    | expected SLA change             |
| `rollback_plan` | fallback version or recovery    |
| `owner`         | accountable team                |

Notes:

- Derive the downstream list from the data map.
- Store the report id in the audit sink.

### Release Freeze and Change Window (Minimal)

> **Goal**: Prevent high-risk releases during sensitive windows.

| Window    | Rule                                | Evidence             |
| --------- | ----------------------------------- | -------------------- |
| Standard  | release only inside approved window | `change_window_id`   |
| Freeze    | market open/close + major events    | `freeze.calendar`    |
| Emergency | P1-only + exec approval             | `freeze.override_id` |

Notes:

- Align windows with the trading calendar and L1 SLA windows.
- All overrides must be logged in the audit sink.

## Data Product Release Flow (L1/L2/L3)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make L1/L2/L3 release expectations explicit.

L1 (hot):

- Publish minute_base v0 + patch first; protect latency.
- Health score and SLA snapshot must be visible.

L2 (warm):

- Enrich within 1-5 minutes; carry patch version metadata.
- Quality and lineage checks must be complete.

L3 (cold/PIT):

- Finalize at T+0/T+1 with PIT reconcile evidence.
- Provide replay window and consistency report.

Notes:

- Tighten thresholds for gold datasets via `catalog.tier`.
- Default to no-go on any active P1 incident.

## Responsibility Matrix (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Clarify ownership for L1/L2/L3 operations.

| Role              | L1                  | L2                      | L3                | Notes                     |
| ----------------- | ------------------- | ----------------------- | ----------------- | ------------------------- |
| Platform          | SLA/compute         | orchestration stability | archive/replay    | unified runbook ownership |
| Data engineering  | ingest/processing   | enrich/clean            | PIT/CDC           | data correctness          |
| Research/analysis | validation/feedback | quality acceptance      | factor validation | business sign-off         |
| Ops               | monitoring/alerts   | monitoring/alerts       | monitoring/alerts | on-call coverage          |

Notes:

- `ownership.team` is the operational owner; `catalog.owner` is the data product owner.
- Escalation uses the incident template and audit events.

## Gray Release and Dual-Write Strategy (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Reduce release risk by running old and new paths in parallel.

Key takeaways:

- Use dual-write only for high-impact changes.
- Keep the window time-boxed and evidence-driven.
- Compare outputs before full promotion.

| Mode       | Use case             | Exit condition     | Evidence               |
| ---------- | -------------------- | ------------------ | ---------------------- |
| Shadow     | read-only comparison | diff \<= threshold | `diff_report.md`       |
| Dual-write | old + new outputs    | stable window      | `dual_write_report.md` |
| Cutover    | switch primary       | SLA stable         | `release.promoted`     |

Notes:

- Record `schema.version` and `release.version` for both paths.
- Dual-write costs must be time-bound and budgeted.

## Change Announcement and Subscriber Confirmation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Ensure downstream consumers acknowledge high-impact changes.

| Stage     | Action                   | Evidence           |
| --------- | ------------------------ | ------------------ |
| Announce  | publish change notice    | `change_notice_id` |
| Confirm   | collect acknowledgements | `subscriber_ack`   |
| Release   | promote after window     | `release.version`  |
| Follow-up | post-release summary     | release report     |

Notes:

- Announcements must include `dataset_id`, `release.version`, and impact radius.
- Auto-notify on tier changes or SLA adjustments.

## Unified Response Matrix

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Standardize signals, actions, owners, and acceptance criteria.

| Signal                    | Action          | Owner    | Acceptance                 | Notes |
| ------------------------- | --------------- | -------- | -------------------------- | ----- |
| `pit.gap.count` > 0       | freeze + replay | platform | `quality.pass`             | P1    |
| `quality.pass=false`      | block publish   | owner    | `quality.pass=true`        | P3    |
| `data.cdc.lag_s` > SLA    | replay window   | ops      | `data.cdc.lag_s` \<= SLA   | P2    |
| `merge.conflict_pct` > 5% | quarantine      | owner    | conflict < 1%              | P2    |
| canary fail               | rollback        | platform | `release.version` restored | P1    |

## Cost Controls and FinOps

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make cost visible and controllable.

| Tag              | Source   | Use             |
| ---------------- | -------- | --------------- |
| `ownership.team` | metadata | cost allocation |
| `catalog.tier`   | metadata | storage class   |
| `resource.queue` | metadata | pool budgeting  |

Guardrails:

- Cap `resource.concurrency` by tier.
- Enforce budget alerts on high-tier pipelines.
- Require `ownership.team` and `catalog.tier` for attribution.
- Block untagged pipelines in prod.

Cost model (minimal):

| Cost driver   | Meter                                              | Attribution      | Control            |
| ------------- | -------------------------------------------------- | ---------------- | ------------------ |
| Compute       | `resource.cpu`/`resource.memory_mb`/`resource.gpu` | `ownership.team` | queue caps         |
| Storage       | `catalog.tier`, `lifecycle.retention_days`         | `catalog.owner`  | retention/archival |
| Network       | cross-region `source.uri`/`sink.uri`               | platform         | locality policy    |
| Orchestration | run count + retries                                | platform         | retry caps         |

Budget enforcement tiers:

| Tier     | Trigger       | Action             | Notes    |
| -------- | ------------- | ------------------ | -------- |
| Warn     | >= 80% budget | notify owner       | no block |
| Throttle | >= 100%       | cap concurrency    | auto     |
| Freeze   | >= 120%       | block non-critical | approval |

Optimization levers:

- Partition sizing and compaction cadence.
- Compression and column pruning.
- Cache hot joins for repeatable windows.
- Reduce retries after deterministic failures.

## Resource Isolation and Quotas (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Protect L1 hot path from shared-resource contention.

Key takeaways:

- L1 workloads run in fixed resource pools and never share with batch jobs.
- Research queries use quotas and concurrency caps; throttling is automatic.
- Retention policy drives storage tiering and approval for overages.

Minimum rules:

- Keep 10-15% capacity headroom for backfill and incident recovery.
- Tag every pipeline with `ownership.team` and `catalog.tier`.
- Enforce `resource.queue` separation for L1/L2/L3 pools.

## Cost Anomaly Detection and Budget Alerts (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Detect unexpected cost spikes before they impact budgets.

| Signal                 | Trigger              | Action                   | Evidence      |
| ---------------------- | -------------------- | ------------------------ | ------------- |
| `cost.daily`           | > 1.2x baseline      | alert owner              | cost report   |
| `cost.variance_pct`    | > 30% week-over-week | investigate              | incident note |
| `budget.remaining_pct` | < 20%                | freeze non-critical runs | change log    |

Notes:

- Use `ownership.team` and `resource.queue` tags for attribution.
- Budget overrides require approval and audit log entry.

## Performance and Capacity Baseline

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Define minimal performance gates for production.

| Metric      | Baseline window | Target    | Action                      |
| ----------- | --------------- | --------- | --------------------------- |
| Throughput  | 7 days          | stable    | scale workers               |
| P95 latency | 7 days          | \<= SLA   | optimize                    |
| CPU usage   | 24 hours        | \<= 80%   | adjust `resource.cpu`       |
| Memory      | 24 hours        | \<= 80%   | adjust `resource.memory_mb` |
| Queue wait  | 24 hours        | \<= 5 min | rebalance `resource.queue`  |

Notes:

- Use p95 for latency and throughput.
- Collect baselines per `catalog.tier`.

Trigger actions (when breached):

| Condition          | Action                     | Owner    | Notes                   |
| ------------------ | -------------------------- | -------- | ----------------------- |
| P95 latency > SLA  | increase `resource.cpu`    | ops      | scale out               |
| Queue wait > 5 min | rebalance queues           | platform | adjust `resource.queue` |
| Memory > 80%       | raise `resource.memory_mb` | ops      | avoid OOM               |
| Throughput drop    | investigate                | owner    | check partitions        |

## Monitoring Dashboard Layout (Minimum)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a baseline platform dashboard layout.

- Ingest: throughput, error rate, end-to-end latency.
- Stream: lag, backlog size, subscription success rate.
- Query: P50/P95/P99 latency, slow query ratio.
- Storage: partition sizes, DFS replica health.
- System: CPU, RAM, disk IO, network.

## Data Product Metrics

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Track product health and adoption.

| Metric    | Signal             | Use            |
| --------- | ------------------ | -------------- |
| Freshness | `data.freshness.s` | SLA compliance |
| Quality   | `quality.pass`     | trust score    |
| Usage     | query counts       | adoption       |

Metric families (minimal):

| Metric          | Definition            | SLO target     | Action         |
| --------------- | --------------------- | -------------- | -------------- |
| Freshness       | event-to-availability | \<= SLA        | alert + replay |
| Completeness    | volume bounds         | within min/max | block publish  |
| Accuracy        | rule-based checks     | `quality.pass` | fail or warn   |
| Reliability     | success rate          | >= 99%         | retry/fix      |
| Usability       | active consumers      | growth         | outreach       |
| Cost efficiency | cost per row          | within budget  | optimize       |

Health score (example): `health_score = 0.4*freshness + 0.3*quality + 0.2*reliability + 0.1*usage`

Metric ownership:

- `catalog.owner` defines product owner.
- `ownership.team` defines ops owner.
- Quality owner signs off on `quality.pass`.

Data product dashboard (minimal):

| Panel     | Metric             | Target        | Action        |
| --------- | ------------------ | ------------- | ------------- |
| Freshness | `data.freshness.s` | \<= SLA       | replay        |
| Quality   | `quality.pass`     | true          | block publish |
| Usage     | query count        | growth        | outreach      |
| Cost      | cost per row       | within budget | optimize      |

Data product SLO template (minimal):

| SLO          | Signal             | Target        | Notes       |
| ------------ | ------------------ | ------------- | ----------- |
| Freshness    | `data.freshness.s` | \<= SLA       | per tier    |
| Quality      | `quality.pass`     | true          | fail blocks |
| Availability | success rate       | >= 99%        | per week    |
| Cost         | cost per row       | within budget | per tier    |

PIT/CDC metrics (product view):

| Metric       | Signal             | Target  | Alert        |
| ------------ | ------------------ | ------- | ------------ |
| CDC lag      | `data.cdc.lag_s`   | \<= SLA | P2 if > SLA  |
| PIT coverage | `pit.coverage_pct` | >= 0.99 | P1 if < 0.95 |
| Gap count    | `pit.gap.count`    | 0       | P1 if > 0    |

Notes:

- Signal names are metrics, not metadata keys.
- Use `pit.gap.count` > 0 to trigger freeze + replay.

PIT/CDC action map:

| Condition                 | Action            | Owner    | Notes         |
| ------------------------- | ----------------- | -------- | ------------- |
| `data.cdc.lag_s` > SLA    | schedule replay   | ops      | warn P2       |
| `pit.coverage_pct` < 0.95 | freeze + backfill | platform | P1            |
| `pit.gap.count` > 0       | quarantine window | owner    | block publish |

Unified PIT/CDC recovery map:

| Signal                    | Action          | Owner    | Recovery point    |
| ------------------------- | --------------- | -------- | ----------------- |
| `pit.gap.count` > 0       | freeze + replay | platform | last checkpoint   |
| `data.cdc.lag_s` > SLA    | replay window   | ops      | checkpoint window |
| `pit.coverage_pct` < 0.95 | backfill        | owner    | snapshot boundary |

Alert threshold map:

| Severity | Signal           | Threshold | Action          |
| -------- | ---------------- | --------- | --------------- |
| P1       | `pit.gap.count`  | > 0       | freeze + replay |
| P2       | `data.cdc.lag_s` | > SLA     | ticket + replay |
| P3       | `quality.pass`   | false     | notify owner    |

PIT/CDC recovery runbook (compact):

| Step      | Action              | Signal             | Exit     |
| --------- | ------------------- | ------------------ | -------- |
| Detect    | `pit.gap.count` > 0 | P1 alert           | freeze   |
| Stabilize | pause compaction    | `audit.degraded=0` | healthy  |
| Backfill  | replay window       | `backfill.window`  | complete |
| Validate  | checksum + quality  | `quality.pass`     | pass     |
| Restore   | lift freeze         | `pit.coverage_pct` | >= 0.99  |

PIT/CDC recovery flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Ops["Ops"]
 direction LR
 A["Gap Detected"]
 B["Freeze Compaction"]
 end
 subgraph Platform["Platform"]
 direction LR
 C["Replay Window"]
 D["Validate Quality"]
 E{Pass}
 end
 subgraph Owner["Owner"]
 direction LR
 F["Restore Service"]
 G["Quarantine Window"]
 end

 A --> B --> C --> D --> E
 E -->|Yes| F
 E -->|No| G

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,C,D,F,G step
 class E decision
```

## Self-Serve Portal and UX

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Let users discover and operate data safely.

| Capability         | Audience | Notes               |
| ------------------ | -------- | ------------------- |
| Catalog + search   | analysts | powered by lineage  |
| Quality dashboards | owners   | show `quality.pass` |
| Access request     | all      | RBAC/ABAC workflow  |

Portal module map:

| Module             | Audience  | Guardrail             | Evidence       |
| ------------------ | --------- | --------------------- | -------------- |
| Catalog search     | analysts  | classification filter | access log     |
| Pipeline templates | engineers | policy lint           | run history    |
| Quality dashboard  | owners    | SLA/SLO view          | audit          |
| Lineage explorer   | all       | redaction             | lineage events |
| Access request     | all       | RBAC/ABAC             | approval trail |

Role capability matrix:

| Role     | Request | Run     | Approve | View raw |
| -------- | ------- | ------- | ------- | -------- |
| Analyst  | yes     | limited | no      | no       |
| Engineer | yes     | yes     | no      | scoped   |
| Owner    | yes     | yes     | yes     | scoped   |
| Admin    | yes     | yes     | yes     | yes      |

Self-serve flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Requester["Requester"]
 direction LR
 R["Request Dataset"]
 F["Fix Request"]
 end
 subgraph Platform["Platform"]
 direction LR
 V["Policy Validate"]
 A{Approve}
 P["Provision Access"]
 end
 subgraph Runtime["Runtime"]
 direction LR
 U["Run Pipeline"]
 M["Monitor Quality"]
 end

 R --> V --> A
 A -->|Yes| P --> U --> M
 A -->|No| F

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class R,V,P,U,M,F step
 class A decision
```

Portal principles:

- Default to safe, least privilege.
- Template-first, config-not-code.
- Visible ownership and lineage.
- Auditable by default.

## Connector Consistency Standard

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep connectors behaviorally consistent.

| Aspect      | Standard           | Notes              |
| ----------- | ------------------ | ------------------ |
| Errors      | classify by type   | retry vs fail      |
| Idempotency | required for sinks | use `sink.mode`    |
| Timeouts    | explicit           | no hidden defaults |

## Source Failover and Degradation (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep pipelines available without hiding data risk.

Key takeaways:

- Primary/secondary is explicit and ordered.
- Failover is adapter-owned and audit-visible.
- Degradation is time-bounded and never silent.

Minimal policy keys (see Policy DSL - Metadata Keys):

- `source.candidates`, `source.failover.mode`
- `source.degrade.policy`, `source.degrade.max_staleness_s`

Operational rules (minimal):

| Trigger                       | Action                        | Evidence                    |
| ----------------------------- | ----------------------------- | --------------------------- |
| primary unhealthy             | failover to next candidate    | audit event + source used   |
| no healthy candidates         | degrade if allowed, else fail | audit event + degraded=true |
| degraded output age too large | fail fast + page              | freshness breach            |

Notes:

- Use `source.failover.mode=manual` for regulated datasets.
- Degraded runs should lower `quality.severity` to warn unless explicitly approved.
- The failover flow is defined in
  [Data Platform - Connectors and IO - Schema and
  Checkpoint](../../../04_CONNECTORS/02_SCHEMA_CHECKPOINT.md#multi-source-failover-and-degradation-minimal).

## Failover/Degrade Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a short, repeatable response when primary sources fail.

Triggers:

- `source.failover.count` > 0
- `source.degraded=true`
- `data.freshness.s` > `obs.freshness_sla_s`

Runbook (minimal):

| Step | Action                                  | Evidence                            | Exit criteria               |
| ---- | --------------------------------------- | ----------------------------------- | --------------------------- |
| 1    | confirm primary outage                  | source health check logs            | issue confirmed             |
| 2    | fail over to next candidate             | audit event with chosen source      | data available              |
| 3    | if no candidates, enable degradation    | audit event + staleness window      | output within max staleness |
| 4    | run quality + volume checks             | `quality.pass`, `data.volume.rows`  | within bounds               |
| 5    | notify owners + open incident           | ticket + `ownership.team`           | tracking created            |
| 6    | restore primary and disable degradation | audit event + freshness back to SLA | `source.degraded=false`     |

Notes:

- Use `source.failover.mode=manual` for critical datasets; require approval before step 2.
- If `source.degrade.max_staleness_s` is breached, fail fast and page.

## Failover Drill Plan (Quarterly, Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Validate failover behavior before an incident.

Plan (minimal):

| Step | Action                              | Evidence                              |
| ---- | ----------------------------------- | ------------------------------------- |
| 1    | choose a representative pipeline    | drill ticket                          |
| 2    | simulate primary outage             | source health check log               |
| 3    | verify auto/manual failover         | audit event + `source.failover.count` |
| 4    | validate freshness + quality bounds | `data.freshness.s`, `quality.pass`    |
| 5    | restore primary and clear degrade   | `source.degraded=false`               |

Notes:

- Run drills on non-peak windows.
- Record results in the audit sink and attach to the drill ticket.

## Failover Alerting Policy (Env + Tier, Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep failover noise low while preserving safety.

| Signal/Condition                           | Dev              | Test             | Prod (Gold/Silver/Bronze)    |
| ------------------------------------------ | ---------------- | ---------------- | ---------------------------- |
| `source.failover.count` > 0                | warn             | ticket           | page / ticket / warn         |
| `source.degraded=true`                     | warn             | ticket           | page / ticket / warn         |
| `data.freshness.s` > `obs.freshness_sla_s` | warn             | ticket           | page / ticket / warn         |
| `staleness_s` > `source.degrade.max_*`     | fail fast + page | fail fast + page | fail fast + page (all tiers) |

Notes:

- Gold tier pages on any failover/degrade event; Silver is ticket; Bronze is warn.
- Use Default Thresholds (Minimal) and Tier-to-Threshold Matrix (Minimal) for default thresholds
  and tier overrides.

## Source Failover Dashboard (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make failover/degradation visible at a glance.

Panels (minimal):

| Panel                  | Signal(s)                                              | Target           | Notes                          |
| ---------------------- | ------------------------------------------------------ | ---------------- | ------------------------------ |
| Failover count         | `source.failover.count`                                | 0 in prod (gold) | group by dataset + tier        |
| Active degradation     | `source.degraded`                                      | false            | show active degraded datasets  |
| Freshness vs max stale | `data.freshness.s` vs `source.degrade.max_staleness_s` | \<= 100%         | for degraded outputs only      |
| Freshness lag          | `data.freshness.s` vs `obs.freshness_sla_s`            | \<= SLA          | overlay SLA band               |
| Quality signal         | `quality.pass`                                         | true             | correlate with failover events |

Notes:

- Filter by `catalog.tier`, `ownership.team`, and `release.version`.
- Annotate with audit events (`source.failover`, `source.degraded`) for context.
- Incident template: [Data Platform - Operations Runbook - Incident Template
  (Minimal)](../../06_INCIDENT_TEMPLATE.md).

Minimal Grafana panel snippet (illustrative):

```json
{
  "title": "Source Failover Count",
  "type": "timeseries",
  "targets": [
    {
      "expr": "sum by (dataset, tier) (source_failover_count)",
      "legendFormat": "{{dataset}}/{{tier}}"
    }
  ],
  "fieldConfig": {
    "defaults": {
      "thresholds": {
        "mode": "absolute",
        "steps": [
          {"color": "green", "value": null},
          {"color": "yellow", "value": 1},
          {"color": "red", "value": 2}
        ]
      }
    }
  }
}
```

Notes:

- Replace `source_failover_count` with your metrics backend naming.
- Use labels for `catalog.tier` and `ownership.team`.

## Backup, Snapshot, and Restore (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Align RPO/RTO targets with dataset tier.

Tier matrix (minimum):

| Tier   | RPO       | RTO        | Snapshot cadence | Restore drill |
| ------ | --------- | ---------- | ---------------- | ------------- |
| Gold   | \<= 5 min | \<= 60s    | every 15 min     | monthly       |
| Silver | \<= 1 h   | \<= 30 min | daily            | quarterly     |
| Bronze | \<= 24 h  | \<= 4 h    | weekly           | semiannual    |

Notes:

- Backups include metadata, access policies, and job configs.
- Restore drills must record `restore_run_id` and verification results.

## Streaming HA and Subscription Failover (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Recover streaming subscriptions without breaking L1 SLAs.

Minimum flow:

1. Detect subscription timeout or disconnect.
1. Resolve new leader and rebuild subscription.
1. Replay from `last_offset` to close gaps.
1. Validate `row_count` and `quality.pass`.

Notes:

- Record failover events in the incident log.
- Replay and validation must not consume L1 hot path pools.

## Vendor SLA and Backup Mapping (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make external vendor SLAs explicit and auditable.

| Vendor   | Datasets      | Ingest mode  | SLA        | Backup      | Notes       |
| -------- | ------------- | ------------ | ---------- | ----------- | ----------- |
| vendor_a | tick/snapshot | private feed | P99 \<= 2s | vendor_b    | dual-source |
| vendor_c | fundamentals  | FTP          | T+1        | local cache | batch       |
| vendor_d | news          | API          | \<= 30m    | local cache | dedupe      |

Notes:

- L1 hot path must have dual sources or a switchable backup.
- Vendor incidents are recorded in `vendor_incident_log`.

## Cross-Region and Data Sovereignty (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Meet data sovereignty and HA needs without violating compliance.

| Scenario        | Pattern                            | Evidence                                         |
| --------------- | ---------------------------------- | ------------------------------------------------ |
| Low-latency     | cross-region subscribe (read-only) | `replication.log`                                |
| Historical sync | batch export/import                | `export_event`                                   |
| Restricted data | masked views only                  | `governance.classification`, `governance.region` |

Notes:

- `governance.classification` + `governance.region` tags drive allowed sync.
- Failover promotion must be approved and audited.

## Chaos Drills and Fault Injection (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Validate RTO/RPO and alerting under controlled failures.

| Drill              | Fault             | Expected            | Evidence     |
| ------------------ | ----------------- | ------------------- | ------------ |
| Source outage      | stop primary feed | failover within SLA | drill report |
| Storage loss       | snapshot restore  | restore \<= RTO     | restore log  |
| Orchestrator stall | pause scheduler   | backlog alert       | incident log |

Notes:

- Run quarterly for gold-tier datasets.
- Record `drill_id`, `release.version`, and `ownership.team`.

## Orchestrator Implementation Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Map connector rules to orchestration behavior.

| Orchestrator     | Required mapping                       | Minimum enforcement       | Notes                                  |
| ---------------- | -------------------------------------- | ------------------------- | -------------------------------------- |
| Airflow          | retries + SLA + dataset inlets/outlets | preserve `inputs/outputs` | map pools to `resource.queue`          |
| Dagster          | op retry policy + assets               | preserve `inputs/outputs` | use asset checks for `quality.*`       |
| Prefect          | task retries + concurrency             | preserve `inputs/outputs` | tag with `ownership.team`              |
| DolphinScheduler | task retry + queue                     | preserve `inputs/outputs` | use worker groups for `resource.queue` |

Notes:

- Retries should not exceed connector retry budget.
- Export lineage via native dataset/asset metadata where possible.

## Orchestrator Differences - Quick

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

| Orchestrator     | Limitation                | Impact            | Workaround               |
| ---------------- | ------------------------- | ----------------- | ------------------------ |
| Airflow          | dataset lineage is coarse | fewer edges       | use `Dataset` ids        |
| Dagster          | asset checks required     | extra config      | define check assets      |
| Prefect          | retries per task          | no DAG-level      | keep retries low         |
| DolphinScheduler | limited datasets          | no native lineage | external lineage adapter |

Behavior contract (minimal):

| Aspect      | Rule                       | Policy keys                       | Failure mode  |
| ----------- | -------------------------- | --------------------------------- | ------------- |
| Idempotency | sinks honor `sink.mode`    | `sink.mode`, `backfill.dedup_key` | fail fast     |
| Checkpoint  | resume with `checkpoint.*` | `checkpoint.*`                    | safe replay   |
| Schema      | validate on read/write     | `schema.*`                        | block         |
| Metrics     | emit `obs.*`               | `obs.*`                           | warn          |
| Timeouts    | explicit in config         | `source.params`                   | retry/timeout |

Error taxonomy (connector-level):

| Error class   | Examples               | Action             | Retry profile |
| ------------- | ---------------------- | ------------------ | ------------- |
| Transient IO  | network reset, timeout | retry              | fast          |
| Rate limit    | throttling, 429        | retry with backoff | slow          |
| Auth          | expired token, denied  | fail fast          | none          |
| Data contract | schema mismatch        | fail fast          | none          |
| Conflict      | duplicate key on merge | idempotent retry   | bounded       |
| Corruption    | checksum mismatch      | quarantine         | none          |

Retry/backoff profiles (adapter-owned):

| Profile | Backoff              | Max attempts | Use case             |
| ------- | -------------------- | ------------ | -------------------- |
| fast    | exponential + jitter | 3            | transient IO         |
| slow    | exponential + jitter | 6            | rate limit           |
| bounded | linear + jitter      | 2            | idempotent conflicts |
| none    | no retry             | 0            | contract/auth        |

Notes:

- Configure profile via `source.params.retry_profile` or `SQL_PARAMS["retry_profile"]`.
- Connector retries handle transient IO; orchestrator retries handle step-level failure.
- Avoid double-retry: if connector retries, keep orchestrator retries low.
- Retry only after idempotent write or with `backfill.dedup_key`.

Retry profile config (minimal):

```python
from di_effect_data.metadata_keys import SQL_DIALECT
from di_effect_data.metadata_keys import SQL_PARAMS

retry_profile_override = {
    "steps": [
        {
            "name": "extract_orders",
            "metadata": {
                "source.type": "rdbms",
                "resource.uri": "res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1",
                SQL_DIALECT: "postgres",
                SQL_PARAMS: {"retry_profile": "slow"},
            },
        },
        {
            "name": "load_orders",
            "metadata": {
                "sink.type": "duckdb",
                "sink.table": "orders_detail",
                "sink.mode": "merge",
                "backfill.dedup_key": "order_id",
                "source.params": {"retry_profile": "bounded"},
            },
        },
    ]
}
```

Capability matrix (minimal):

| Capability  | Source        | Sink          | Notes              |
| ----------- | ------------- | ------------- | ------------------ |
| Incremental | watermark     | merge         | required for large |
| Partitioned | `partition.*` | `partition.*` | required           |
| Bulk load   | batch fetch   | bulk write    | optional           |
| Pushdown    | predicates    | n/a           | prefer             |

Connector capability matrix (by source/sink):

| System    | Incremental | Idempotent | Replay  | Notes                          |
| --------- | ----------- | ---------- | ------- | ------------------------------ |
| RDBMS     | yes         | yes        | window  | use `resource.uri` + watermark |
| S3/File   | partial     | yes        | window  | rely on partitioning           |
| API       | partial     | no         | bounded | rate limits                    |
| FTP       | no          | no         | manual  | extract-only                   |
| DuckDB    | n/a         | yes        | window  | local sink                     |
| DolphinDB | yes         | yes        | window  | `DDB_*` scripts                |

Acceptance checklist (end-to-end):

| Check     | Signal                | Scope     | Pass          |
| --------- | --------------------- | --------- | ------------- |
| Row count | `obs.volume.min/max`  | partition | within bounds |
| Checksum  | hash diff             | window    | match         |
| Latency   | `data.freshness.s`    | pipeline  | \<= SLA       |
| Drift     | `obs.drift.threshold` | window    | \<= threshold |
| Replay    | `backfill.window`     | window    | consistent    |

Connector test checklist:

- Deterministic row counts and checksums.
- Idempotent writes for retries.
- Checkpoint resume within window.
- Error classification mapping validated.
- Lineage emission on success.

## Multi-Cloud and Multi-Env Migration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep migrations predictable and reversible.

| Step    | Action        | Notes                 |
| ------- | ------------- | --------------------- |
| Plan    | diff configs  | isolate env overrides |
| Dry run | replay window | compare checksums     |
| Cutover | pin release   | rollback path ready   |

Notes:

- Keep env config in external YAML or typed config.
- Always pin `release.version` for migrations.

Config layering (recommended):

| Layer  | Owner    | Scope           | Example             |
| ------ | -------- | --------------- | ------------------- |
| Base   | platform | shared defaults | `resource.*`        |
| Env    | ops      | dev/test/prod   | `trigger.*`         |
| Region | infra    | residency       | `governance.region` |
| Secret | security | credentials     | vault ref           |

Migration modes:

| Mode           | Use                | Risk   | Notes           |
| -------------- | ------------------ | ------ | --------------- |
| Dual run       | validation         | low    | compare outputs |
| Canary         | limited partitions | medium | fast rollback   |
| Blue/green     | cutover            | medium | isolate risk    |
| Lift-and-shift | infra move         | high   | re-validate     |

## Migration Runbook Flow - Cutover/Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make cutover reversible with explicit gates.

```mermaid
%%{init: {"flowchart": {"curve": "basis", "defaultRenderer": "dagre", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Plan["Plan/Prep"]
 direction LR
 A["Plan Diff"]
 B["Baseline Snapshot"]
 end
 subgraph Validate["Validate"]
 direction LR
 C["Dual Run Window"]
 D["Compare Checksums"]
 E{Gate Pass}
 K["Fix Config"]
 end
 subgraph Cutover["Cutover"]
 direction LR
 F["Cutover Release"]
 end
 subgraph Observe["Observe"]
 direction LR
 G["Monitor SLO"]
 H{Stable}
 I["Finalize Cleanup"]
 J["Rollback Release"]
 end

 A --> B --> C --> D --> E
 E -->|Yes| F --> G --> H
 E -->|No| K --> C
 H -->|Yes| I
 H -->|No| J

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,C,D,F,G,I,J,K step
 class E,H decision
```

Parity checks:

- Dataset counts and checksums match.
- `quality.pass` matches by window.
- Lineage edges stable after cutover.
- Alert volume does not increase.

Data residency rules:

- Keep data in-region when required.
- Enforce `source.uri`/`sink.uri` locality.
- Audit cross-region transfers.

## Dev/Test/Prod Promotion Gates

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Provide a clear release path with rollback guards.

| Stage | Entry criteria    | Required checks                    | Blockers          |
| ----- | ----------------- | ---------------------------------- | ----------------- |
| Dev   | policy lint       | unit tests                         | schema errors     |
| Test  | replay window     | checksum + quality + impact report | drift > threshold |
| Prod  | approval + canary | SLA + lineage + impact report      | audit missing     |

Notes:

- Use `release.version` and the script registry hash (`script.hash`) for promotion.
- If `quality.pass=false`, block promotion.
- Lineage gate assumes `lineage.emit=true` in metadata.
- Impact report uses Impact Analysis Report Template template and must be stored in the audit sink.

## Release Event Stream - Publish and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Make release lifecycle auditable with minimal, stable events.

Key takeaways:

- Release events are signals, not metadata keys.
- Events are emitted by adapters or CI gates.

| Event                    | When          | Required fields                                    |
| ------------------------ | ------------- | -------------------------------------------------- |
| `release.proposed`       | pre-gate      | `release.version`, `script.hash` (registry), `env` |
| `release.canary.started` | canary start  | `release.version`, `run_id`, `env`                 |
| `release.promoted`       | prod promote  | `release.version`, `env`, `actor`                  |
| `release.blocked`        | gate fail     | `release.version`, `reason`, `env`                 |
| `release.rolled_back`    | rollback      | `release.version`, `prior.version`, `env`          |
| `release.finalized`      | stable window | `release.version`, `env`, `time`                   |

Rules:

- Always include `release.version` and the script registry hash (`script.hash`) where available.
- Capture `reason` for blocked or rollback events.

Release and rollback runbook (compact):

| Step      | Action                 | Signal             | Fallback      |
| --------- | ---------------------- | ------------------ | ------------- |
| Preflight | lock config + validate | policy lint pass   | stop          |
| Canary    | run small window       | `quality.pass`     | rollback      |
| Monitor   | check SLA + lineage    | `data.freshness.s` | freeze        |
| Promote   | pin version            | `release.version`  | rollback      |
| Rollback  | re-pin prior           | `release.version`  | manual replay |

Release acceptance checklist (compact):

| Check     | Signal                 | Pass          | Action           |
| --------- | ---------------------- | ------------- | ---------------- |
| Quality   | `quality.pass`         | true          | promote          |
| Lineage   | `lineage.emitted`      | true          | promote          |
| Freshness | `data.freshness.s`     | \<= SLA       | promote          |
| Data map  | `data.map.index.lag_s` | \<= SLA       | promote          |
| Cost      | cost per row           | within budget | optimize         |
| Audit     | `audit.sink`           | present       | block if missing |

Acceptance signal map:

| Domain    | Signal                 | Source          | Gate     |
| --------- | ---------------------- | --------------- | -------- |
| Quality   | `quality.pass`         | quality adapter | block    |
| Lineage   | `lineage.emitted`      | lineage adapter | block    |
| Freshness | `data.freshness.s`     | obs             | warn     |
| Data map  | `data.map.index.lag_s` | index job       | warn     |
| Cost      | cost per row           | finops          | optimize |

Governance exception flow (minimal):

| Step    | Action            | Approval | Audit              |
| ------- | ----------------- | -------- | ------------------ |
| Request | submit exception  | owner    | `access.requested` |
| Review  | risk assessment   | security | `access.reviewed`  |
| Grant   | time-bound access | admin    | `access.granted`   |
| Expire  | auto revoke       | system   | `access.revoked`   |

Release runbook flow:

```mermaid
%%{init: {"flowchart": {"curve": "basis", "htmlLabels": true, "nodeSpacing": 36, "padding": 8, "rankSpacing": 44}, "theme": "base", "themeVariables": {"fontSize": "12px"}}}%%
graph LR
 subgraph Preflight["Preflight"]
 direction LR
 A["Preflight Validate"]
 end
 subgraph Canary["Canary"]
 direction LR
 B["Canary Run"]
 C{Quality Pass}
 D["Rollback Version"]
 end
 subgraph Observe["Observe"]
 direction LR
 E["Monitor SLA"]
 F{Stable}
 end
 subgraph Promote["Promote"]
 direction LR
 G["Promote Release"]
 H["Record Audit"]
 end

 A --> B --> C
 C -->|No| D
 C -->|Yes| E --> F
 F -->|No| D
 F -->|Yes| G --> H

 classDef step fill:#f8fafc,stroke:#334155,stroke-width:2px,color:#0f172a
 classDef decision fill:#fff7ed,stroke:#f59e0b,stroke-width:2px,color:#7c2d12
 class A,B,D,E,G,H step
 class C,F decision
```

## Data Map Operations - Refresh, Gap Detection, Ownership Sync

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Other Focus Areas - Reliability and
  Integration](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Keep the data map accurate and reliable with explicit operational runbooks.

Key takeaways:

- Refresh pipelines are scheduled and monitored like production jobs.
- Gap detection compares expected vs emitted lineage.
- Ownership sync is enforced before prod promotion for gold tier.

Refresh jobs (minimal):

| Job                   | Cadence | Input                               | Output               | Owner    |
| --------------------- | ------- | ----------------------------------- | -------------------- | -------- |
| Catalog sync          | hourly  | script registry + pipeline registry | catalog entities     | platform |
| Lineage consolidation | hourly  | lineage events + DAG edges          | lineage edges        | platform |
| Search index refresh  | hourly  | catalog + lineage snapshot          | search index         | platform |
| Ownership sync        | daily   | `ownership.team` + `catalog.owner`  | normalized ownership | platform |

Gap detection rules:

| Rule                           | Signal                  | Action         | Notes                       |
| ------------------------------ | ----------------------- | -------------- | --------------------------- |
| Missing expected lineage edges | `lineage.gap.count`     | alert + replay | compare expected vs emitted |
| Low coverage for gold tier     | `lineage.coverage_pct`  | page + freeze  | block prod promotion        |
| Stale lineage snapshot         | `lineage.refresh.lag_s` | resync job     | refresh cadence breach      |
| Stale catalog snapshot         | `catalog.refresh.lag_s` | resync job     | refresh cadence breach      |

Ownership sync rules:

| Rule                            | Signal                   | Action                  | Notes                     |
| ------------------------------- | ------------------------ | ----------------------- | ------------------------- |
| Missing owner for gold datasets | `catalog.owner.missing`  | block prod + notify     | must set `catalog.owner`  |
| Owner mismatch vs registry      | `ownership.drift.count`  | open ticket + reconcile | registry vs catalog       |
| Missing operational team        | `ownership.team.missing` | block prod + notify     | `ownership.team` required |

Runbook (compact):

| Step     | Signal                  | Action                   | Exit criteria     |
| -------- | ----------------------- | ------------------------ | ----------------- |
| Detect   | `lineage.gap.count`     | alert + freeze           | gap closed        |
| Resync   | `catalog.refresh.lag_s` | run catalog sync job     | lag \<= SLA       |
| Repair   | `ownership.drift.count` | reconcile ownership      | drift == 0        |
| Validate | `lineage.coverage_pct`  | replay window + checksum | coverage >= 0.99  |
| Restore  | `data.map.index.lag_s`  | rebuild index + verify   | index lag \<= SLA |

Index rebuild strategy:

| Mode         | Trigger                    | Latency | Cost |
| ------------ | -------------------------- | ------- | ---- |
| Incremental  | hourly sync, small diffs   | low     | low  |
| Full rebuild | schema change, large drift | high    | high |

| Mode         | Risk                 | Use case                  |
| ------------ | -------------------- | ------------------------- |
| Incremental  | missed edges         | default path              |
| Full rebuild | lowest inconsistency | major change or incidents |

Decision rule (minimal):

- If `lineage.gap.count` > 0 or index lag > 2x SLA, run full rebuild.
- Otherwise use incremental rebuild.

Notes:

- Signals are metrics, not metadata keys.
- Ownership sync does not require script content access.

## Data Map Backfill and Rebuild (Minimal)

> **Goal**: Recover the data map from authoritative logs when gaps occur.

Key takeaways:

- Backfill uses audit + lineage events; no script access required.
- Rebuild is a controlled, time-bounded operation.

| Step     | Input                       | Action                    | Exit criteria     |
| -------- | --------------------------- | ------------------------- | ----------------- |
| Freeze   | `lineage.gap.count` > 0     | pause index refresh       | gap confirmed     |
| Backfill | lineage + audit logs        | replay events for window  | coverage >= 0.99  |
| Rebuild  | catalog snapshot + lineage  | rebuild search index      | index lag \<= SLA |
| Verify   | coverage + freshness checks | compare to SLO thresholds | alerts cleared    |

Notes:

- Prefer incremental backfill; use full rebuild after schema changes or large drift.

## Other Focus Areas - Reliability and Integration

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Reliability and
  Integration](../04_RELIABILITY_INTEGRATION.md)

## Section Index

This document is split into focused sections:

- [Automated Regression and Replay
  Testing](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/01_1_AUTOMATED_REGRESSION_AND_REPLAY_TESTING.md)
- [Alerting Strategy and
  Tiering](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/02_2_ALERTING_STRATEGY_AND_TIERING.md)
- [Integration Go-Live Checklist
  (Minimum)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/03_3_INTEGRATION_GO_LIVE_CHECKLIST_MINIMUM.md)
- [Canary and Rollback Template
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/04_3_1_CANARY_AND_ROLLBACK_TEMPLATE_MINIMAL.md)
- [Production Change Gate
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/05_3_2_PRODUCTION_CHANGE_GATE_MINIMAL.md)
- [Data Product Release Flow
  (L1/L2/L3)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/06_3_3_DATA_PRODUCT_RELEASE_FLOW_L1_L2_L3.md)
- [Responsibility Matrix
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/07_3_4_RESPONSIBILITY_MATRIX_MINIMAL.md)
- [Gray Release and Dual-Write Strategy
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/08_3_5_GRAY_RELEASE_AND_DUAL_WRITE_STRATEGY_MINIMAL.md)
- [Change Announcement and Subscriber Confirmation
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/09_3_6_CHANGE_ANNOUNCEMENT_AND_SUBSCRIBER_CONFIRMATION_MINIMAL.md)
- [Unified Response
  Matrix](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/10_4_UNIFIED_RESPONSE_MATRIX.md)
- [Cost Controls and
  FinOps](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/11_4_COST_CONTROLS_AND_FINOPS.md)
- [Resource Isolation and Quotas
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/12_4_1_RESOURCE_ISOLATION_AND_QUOTAS_MINIMAL.md)
- [Cost Anomaly Detection and Budget Alerts
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/13_4_2_COST_ANOMALY_DETECTION_AND_BUDGET_ALERTS_MINIMAL.md)
- [Performance and Capacity
  Baseline](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/14_5_PERFORMANCE_AND_CAPACITY_BASELINE.md)
- [Monitoring Dashboard Layout
  (Minimum)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/15_5_1_MONITORING_DASHBOARD_LAYOUT_MINIMUM.md)
- [Data Product
  Metrics](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/16_6_DATA_PRODUCT_METRICS.md)
- [Self-Serve Portal and
  UX](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/17_7_SELF_SERVE_PORTAL_AND_UX.md)
- [Connector Consistency
  Standard](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/18_8_CONNECTOR_CONSISTENCY_STANDARD.md)
- [Source Failover and Degradation
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/19_8_1_SOURCE_FAILOVER_AND_DEGRADATION_MINIMAL.md)
- [Failover/Degrade Runbook
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/20_8_2_FAILOVER_DEGRADE_RUNBOOK_MINIMAL.md)
- [Failover Drill Plan (Quarterly,
  Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/21_8_3_FAILOVER_DRILL_PLAN_QUARTERLY_MINIMAL.md)
- [Failover Alerting Policy (Env + Tier,
  Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/22_8_4_FAILOVER_ALERTING_POLICY_ENV_TIER_MINIMAL.md)
- [Source Failover Dashboard
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/23_8_5_SOURCE_FAILOVER_DASHBOARD_MINIMAL.md)
- [Backup, Snapshot, and Restore
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/24_8_6_BACKUP_SNAPSHOT_AND_RESTORE_MINIMAL.md)
- [Streaming HA and Subscription Failover
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/25_8_7_STREAMING_HA_AND_SUBSCRIPTION_FAILOVER_MINIMAL.md)
- [Vendor SLA and Backup Mapping
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/26_8_8_VENDOR_SLA_AND_BACKUP_MAPPING_MINIMAL.md)
- [Cross-Region and Data Sovereignty
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/27_8_9_CROSS_REGION_AND_DATA_SOVEREIGNTY_MINIMAL.md)
- [Chaos Drills and Fault Injection
  (Minimal)](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/28_8_10_CHAOS_DRILLS_AND_FAULT_INJECTION_MINIMAL.md)
- [Orchestrator Implementation
  Checklist](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/29_9_ORCHESTRATOR_IMPLEMENTATION_CHECKLIST.md)
- [Orchestrator Differences -
  Quick](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/30_ORCHESTRATOR_DIFFERENCES_QUICK.md)
- [Multi-Cloud and Multi-Env
  Migration](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/31_MULTI_CLOUD_AND_MULTI_ENV_MIGRATION.md)
- [Migration Runbook Flow -
  Cutover/Rollback](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/32_MIGRATION_RUNBOOK_FLOW_CUTOVER_ROLLBACK.md)
- [Dev/Test/Prod Promotion
  Gates](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/33_DEV_TEST_PROD_PROMOTION_GATES.md)
- [Release Event Stream - Publish and
  Rollback](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/34_RELEASE_EVENT_STREAM_PUBLISH_AND_ROLLBACK.md)
- [Data Map Operations - Refresh, Gap Detection, Ownership
  Sync](02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/35_DATA_MAP_OPERATIONS_REFRESH_GAP_DETECTION_OWNERSHIP_SYNC.md)

For cross-links and navigation, use the section index above.

## Data Platform - Operations Runbook - Reliability and Integration

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](04_RELIABILITY_INTEGRATION/01_CONTENTS.md)
- [Other Focus Areas - Reliability and
  Integration](04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

For cross-links and navigation, use the section index above.

## Data Platform - Operations Runbook - Operational Checklist

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Operational Checklist](#operational-checklist)
- [Data Product Acceptance Checklist (Minimal)](#data-product-acceptance-checklist-minimal)
- [Data Product Tier Change Checklist (Minimal)](#data-product-tier-change-checklist-minimal)
- [Data Product Retirement Checklist (Minimal)](#data-product-retirement-checklist-minimal)
- [Retirement Notice Windows (Minimal)](#retirement-notice-windows-minimal)
- [Data Map Operations Checklist](#data-map-operations-checklist)
- [Operational Reporting - Minimal](#operational-reporting---minimal)
- [Troubleshooting - Airflow MySQL Auth](#troubleshooting---airflow-mysql-auth)
- [Troubleshooting - Airflow Metadata DB](#troubleshooting---airflow-metadata-db)
- [Troubleshooting - Airflow DAG Serialization](#troubleshooting---airflow-dag-serialization)
- [Troubleshooting - Airflow Logical Date](#troubleshooting---airflow-logical-date)


## Operational Checklist

Key takeaways:

- Versioning and observability are non-optional.
- Compatibility must be preserved across adapters.
- Policy keys follow the policy registry
  (`di_effect_data/pkgdata/policy/registry.toml`); Policy DSL - Metadata Keys in
  [Policy DSL - Metadata Keys](../90_APPENDIX/02_POLICY_DSL_METADATA_KEYS.md) is the documentation
  mirror; signals are emitted by adapters and hooks.
- Hot path SLA handling is centralized in [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](07_HOT_PATH_SLA_RUNBOOK.md).

Summary:

| Area                  | Must-have                          |
| --------------------- | ---------------------------------- |
| Code-as-config        | metadata in code + typed overrides |
| Versioning            | pinned releases and safe rollback  |
| Observability/Lineage | lineage + audit signals            |
| Adapter compatibility | parity and policy mapping          |

Detail checklist:

- **Code-as-config**: metadata in code -> PipelineSpec; env overrides via typed config;
  dynaconf/python-dotenv/pydantic v1.
- **Versioning**: `release.version` tagged; breaking schema => new version; backfills pinned to
  release; rollback via adapter runbooks.
- **Change window**: release freeze calendar; emergency override requires approval; log
  `change_window_id` + `freeze.override_id`.
- **Observability/Lineage**: Result metadata for tracing/audit; tags + `ownership.team` route
  signals; `inputs/outputs` export lineage; hooks/logs emitted by adapters; runtime context
  normalized.
- **Dependency map**: maintain critical dependency list + owners; drill annually; store evidence in
  the audit sink.
- **Adapter compatibility**: preserve order + edges; map retries/timeouts; preserve Result
  boundaries; DI stays inside task execution; runtime overrides allowed; local parity; stable export
  ids; respect parallelism/checkpoint; enforce resource/SLA; redaction/governance on outputs/logs.


## Data Product Acceptance Checklist (Minimal)

> **Goal**: Gate production data products with consistent evidence.

| Gate               | Threshold                             | Evidence                      |
| ------------------ | ------------------------------------- | ----------------------------- |
| L1 SLA coverage    | P99 \<= 5s for >= 95% trading windows | hot path dashboard            |
| Quality gates      | `quality.pass=true`, key checks pass  | quality report                |
| PIT reconcile      | `pit.gap.count=0`, diff \<= 0.5%      | PIT report                    |
| Lineage + audit    | lineage emitted + audit sink healthy  | lineage snapshot + audit logs |
| Rollback + degrade | drills recorded and approved          | drill record + runbook        |

Evidence bundle (minimum):

- `sla_metrics.csv`, `quality_report.json`, `lineage_snapshot.json`
- `release_notes.md`, `runbook.md`, `diff_report.md`

Notes:

- For non-L1 datasets, apply tier thresholds via Tier-to-Threshold Matrix (Minimal).
- Any active P1 incident defaults to no-go.


## Data Product Tier Change Checklist (Minimal)

> **Goal**: Promote or demote tiers with consistent evidence.

Upgrade criteria (minimal):

| Requirement | Threshold          | Evidence         |
| ----------- | ------------------ | ---------------- |
| SLA         | >= 99% for 30 days | SLA dashboard    |
| Quality     | pass rate >= 99%   | quality report   |
| Lineage     | coverage >= 95%    | lineage snapshot |
| Support     | on-call coverage   | runbook          |

Downgrade triggers (minimal):

| Trigger          | Window             | Action          |
| ---------------- | ------------------ | --------------- |
| SLA breach       | 7 days             | demote tier     |
| Quality fail     | 3 consecutive runs | demote tier     |
| Cost over budget | 2 cycles           | review + demote |

Notes:

- Record tier changes in the data map with reasons and timestamps.
- Notify subscribers before tier changes.


## Data Product Retirement Checklist (Minimal)

> **Goal**: Retire datasets without breaking downstream consumers.

| Step       | Requirement                         | Evidence            |
| ---------- | ----------------------------------- | ------------------- |
| Deprecate  | set `deprecated=true` + replacement | change notice       |
| Transition | dual-run window                     | diff report         |
| Migrate    | downstream acknowledgements         | `subscriber_ack`    |
| Freeze     | read-only + archive                 | data map update     |
| Purge      | follow retention/legal hold         | `purge_report.json` |

Notes:

- Apply legal hold rules before purge.
- Tie retirement to `dataset_id` and `release.version`.


## Retirement Notice Windows (Minimal)

> **Goal**: Provide default notice windows by tier for deprecation and retirement.

| Tier   | Default notice window | Notes                    |
| ------ | --------------------- | ------------------------ |
| Gold   | >= 90 days            | external notice required |
| Silver | >= 60 days            | negotiable               |
| Bronze | >= 30 days            | minimal impact           |

Notes:

- Override by contract or regulatory obligations.
- Record approved overrides in change notices and the data map.


## Data Map Operations Checklist

Key takeaways:

- Data map freshness is an SLO, not a best-effort task.
- Ownership and lineage gaps block production for gold tier.

| Area                | Requirements                                                                                         |
| ------------------- | ---------------------------------------------------------------------------------------------------- |
| Refresh cadence     | catalog + lineage + index jobs scheduled; verify `catalog.refresh.lag_s` and `lineage.refresh.lag_s` |
| Coverage            | `lineage.coverage_pct` >= 0.99 for gold; gap count = 0                                               |
| Ownership integrity | `catalog.owner` and `ownership.team` present; drift resolved before prod                             |
| UI reliability      | `data.map.ui.p95_ms` \<= 800 and error rate \<= 1%                                                   |
| Audit trail         | snapshots stored in audit sink; data map updates are auditable                                       |

Notes:

- Fail prod promotion when gold-tier lineage coverage < 0.99.
- Ownership sync runs daily; rerun after registry changes.


## Operational Reporting - Minimal

Key takeaways:

- Reports are summary-only; no business logic exposure.
- Use stable signals and audit logs as the source.

Required report (weekly):

- freshness and quality summary
- PIT/CDC incidents and recovery actions
- data map health (`lineage.coverage_pct`, `data.map.index.lag_s`)
- release/promotion activity
- top cost drivers by `ownership.team`

Template: see Ops Report Template (Minimal) (Ops Report Template) in
[Ops Report Template (Minimal)](../90_APPENDIX/18_OPS_REPORT_TEMPLATE_MINIMAL.md).


## Troubleshooting - Airflow MySQL Auth

Key takeaways:

- Ensure the integration stack is up and MySQL users are provisioned.
- Align env vars with the bootstrap user (`admin` by default).

Checklist:

- Run RUN-42 to recreate MySQL users if Airflow tasks log `Access denied for user 'app'@...`.
- Verify `DI_EFFECT_IT_MYSQL_USER`/`DI_EFFECT_IT_MYSQL_PASSWORD` against
  `.config/env/integration/.env.integration.local`.
- Switch to `DI_EFFECT_IT_MYSQL_USER=admin` when using the default integration stack.


## Troubleshooting - Airflow Metadata DB

Key takeaways:

- Airflow metadata is stored in Postgres; corruption or checksum errors require a reset.
- Bring up the integration stack before Airflow to ensure the DB is ready.

Checklist:

- Stop Airflow (RUN-28 `down`), remove `var/tools/integration/postgres`, then restart RUN-33 and
  RUN-28.
- Recreate Airflow users if needed (`airflow users create` runs in the compose entrypoint).


## Troubleshooting - Airflow DAG Serialization

Key takeaways:

- Airflow 3 keeps multiple serialized DAG versions; CLI listing can show duplicates.
- Use `airflow dags list --local` to avoid serialized duplication in listings.

Checklist:

- Use `RUN-29` with `airflow dags list --local` when inspecting DAGs.
- Clear or replace old runs with `RUN-26 --replace` if the logical date is already used.


## Troubleshooting - Airflow Logical Date

Key takeaways:

- Airflow treats logical dates as UTC when no offset is provided.
- Future logical dates stay queued and will not execute.

Checklist:

- Trigger with a UTC timestamp or explicit offset (example:
  `--logical-date 2026-02-10T01:58:03+00:00`).
- Clear stuck future-dated runs with `RUN-26 clean --states queued,running` before re-triggering.

## Data Platform - Operations Runbook - Incident Template (Minimal)

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Contents

- [Purpose](#purpose)
- [Template (Minimal)](#template-minimal)
- [Flow (Alert -> Ticket -> Postmortem)](#flow-alert---ticket---postmortem)
- [Escalation and On-Call Collaboration (Minimal)](#escalation-and-on-call-collaboration-minimal)


## Purpose

> **Goal**: Provide a compact incident template for failover/degrade events.


## Template (Minimal)

| Field              | Description                       |
| ------------------ | --------------------------------- |
| Incident ID        | unique id                         |
| Start time         | incident start (UTC)              |
| Affected datasets  | dataset ids                       |
| Trigger            | signal(s) and thresholds          |
| Source status      | primary + fallback health         |
| Degradation status | `source.degraded` true/false      |
| Staleness          | `data.freshness.s` and max stale  |
| Owner              | `ownership.team`                  |
| Actions            | failover, replay, rollback        |
| Resolution         | restored primary, back within SLA |
| Evidence           | audit events + dashboards         |
| Postmortem         | link to review                    |

Notes:

- Use this template for failover drills and real incidents.
- Attach audit payloads from Source Failover Audit Payload (Minimal) when available.


## Flow (Alert -> Ticket -> Postmortem)

| Step | Action                       | Output                    |
| ---- | ---------------------------- | ------------------------- |
| 1    | alert triggers               | alert record              |
| 2    | create ticket + assign owner | incident ticket           |
| 3    | resolve + record evidence    | resolution + audit links  |
| 4    | postmortem review            | review doc + action items |

Notes:

- Keep the postmortem lightweight for Bronze tier; full review for Gold.


## Escalation and On-Call Collaboration (Minimal)

> **Goal**: Keep response ownership explicit and time-bound.

| Severity | Trigger (example)          | Response target      | Owner          | Comms                           |
| -------- | -------------------------- | -------------------- | -------------- | ------------------------------- |
| P1       | SLA breach, quality fail   | mitigate < 5 min     | platform + ops | incident channel + stakeholders |
| P2       | backlog growth, lag breach | acknowledge < 30 min | platform       | ticket + update                 |
| P3       | non-critical drift         | acknowledge < 1 day  | owner          | weekly report                   |

Notes:

- Route by `catalog.tier` (gold pages by default).
- Always attach `run_id` + `release.version` in alerts.

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

- [Scope](02_SCOPE.md)

- [SLOs and Budget](03_SLOS_AND_BUDGET.md)

- [Error Budget and Go-No-Go (Minimal)](04_ERROR_BUDGET_AND_GO_NO_GO_MINIMAL.md)

- [Signals and Dashboards](05_SIGNALS_AND_DASHBOARDS.md)

- [Alert Tiering](06_ALERT_TIERING.md)

- [Consumer SLO Mapping](07_CONSUMER_SLO_MAPPING.md)

- [Dataset Overrides](08_DATASET_OVERRIDES.md)

- [Audit Payload Template](09_AUDIT_PAYLOAD_TEMPLATE.md)

- [Data Map Status Template](10_DATA_MAP_STATUS_TEMPLATE.md)

- [Dataset Health Score](11_DATASET_HEALTH_SCORE.md)

- [Health Alert Routing (Minimal)](12_HEALTH_ALERT_ROUTING_MINIMAL.md)

- [Backlog Limit Baselines](13_BACKLOG_LIMIT_BASELINES.md)

- [Override Approval Checklist](14_OVERRIDE_APPROVAL_CHECKLIST.md)

- [Escalation Playbook](15_ESCALATION_PLAYBOOK.md)

- [Incident Communications](16_INCIDENT_COMMUNICATIONS.md)

- [Degradation Ladder](17_DEGRADATION_LADDER.md)

- [Backfill and Reconcile](18_BACKFILL_AND_RECONCILE.md)

- [Failover and Resilience](19_FAILOVER_AND_RESILIENCE.md)

- [Daily Checklist](20_DAILY_CHECKLIST.md)

- [Ownership and On-Call](21_OWNERSHIP_AND_ON_CALL.md)

- [Related References](22_RELATED_REFERENCES.md)

## Scope

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Define the centralized hot path SLA runbook for quant workloads.

Applies to:

- L1 centralized hot path (tick/quote/snapshot + minute bars).
- Central backhaul from colo feeds (L0 is out of scope).
- Multi-tenant production workloads (research, trading, risk, reporting).

Does not cover:

- L0 colo ultra-low latency systems.
- L3 batch-only datasets (covered in PIT/CDC operations docs).

## SLOs and Budget

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Fix the SLA and enforce a strict latency budget.

SLO targets:

| Dataset             | SLA target               | Notes                 |
| ------------------- | ------------------------ | --------------------- |
| tick/quote/snapshot | \<= 5s end-to-end        | event_time -> publish |
| minute_base v0      | \<= 5s after minute end  | strict publish window |
| minute_patch        | \<= 60s after late event | patch is append-only  |
| L2 intraday enrich  | \<= 5 min                | may patch L1 outputs  |
| L3 finalize         | T+0/T+1                  | PIT correctness gate  |

Budget allocation (P99, example):

- ingest/backhaul \<= 1.5s
- normalize + dedupe \<= 0.7s
- aggregate + write \<= 2.0s
- publish \<= 0.8s

Notes:

- If any stage exceeds budget for 3 consecutive windows, trigger degradation.
- L3 finalization can lag without violating L1 SLA.
- Track stage timing where available so budgets are observable, not inferred.

## Error Budget and Go-No-Go (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Tie hot path changes to SLA compliance and prevent slow drift.

Error budget (example, monthly):

- Window: 1 minute.
- Target: 99.9% of windows meet `hot.e2e_latency_ms` p99 \<= 5000 and `hot.publish_error_rate` \<=
  1%.
- Budget: `total_windows * 0.1%` (20 trading days * 390 minutes = 7800 windows -> 7-8 windows).
- Track by dataset when possible; roll up by `catalog.tier`.

Budget burn actions (minimal):

| Condition                          | Action                                                      |
| ---------------------------------- | ----------------------------------------------------------- |
| > 50% budget burn before mid-month | freeze non-critical changes; require approval for overrides |
| > 80% budget burn                  | no-go for new releases; prefer degradation ladder           |
| >= 100% budget burn                | declare incident; reduce scope until stable                 |

Go/No-Go checklist (major change or new dataset):

| Gate              | Threshold                                       | Evidence                               |
| ----------------- | ----------------------------------------------- | -------------------------------------- |
| L1 P99 coverage   | \<= 5s for >= 95% trading windows (last 5 days) | hot path dashboard                     |
| Patch backlog     | \<= tier threshold for >= 95% windows           | patch backlog panel                    |
| PIT reconcile     | diff \<= 0.5% for last backfill window          | PIT report                             |
| Failover drill    | RTO \<= 60s, no data gap                        | drill record (see reliability runbook) |
| Runbook readiness | on-call + rollback plan approved                | audit event                            |

Notes:

- Use `catalog.tier` to tighten thresholds for gold datasets.
- If any P1 incident is active, default to no-go.

## Signals and Dashboards

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Monitor the hot path with a minimal, actionable signal set.

Latency and freshness:

- `hot.e2e_latency_ms` (p95, p99)
- `hot.minute_publish_delay_ms`
- `stream.watermark_lag_ms`
- `stream.ingest_lag_ms`

Throughput and backpressure:

- `hot.events_per_s`
- `stream.backpressure_ratio`
- `ddb.write_rows_s`

Reliability:

- `hot.publish_error_rate`
- `patch.backlog_rows`
- `patch.max_version_gap`

Dashboards:

- Hot path SLA (latency + freshness).
- Patch backlog and late-event rate.
- DolphinDB write health (latency, failures).
- Consumer lag (Kafka/Redis offsets).

## Alert Tiering

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep paging aligned to business impact.

| Severity | Trigger                                        | Action               | Owner          |
| -------- | ---------------------------------------------- | -------------------- | -------------- |
| P1       | `hot.e2e_latency_ms` p99 > 5000 for 3 windows  | page + degrade       | ops + platform |
| P1       | `hot.publish_error_rate` > 1% for 2 windows    | page + failover      | ops            |
| P2       | `stream.watermark_lag_ms` > 3000 for 5 windows | ticket + tune        | platform       |
| P2       | `patch.backlog_rows` > threshold               | ticket + batch patch | data eng       |
| P3       | `stream.backpressure_ratio` > 1.0 for 10 min   | notify + rebalance   | ops            |

Notes:

- Always include `release.version` and `ownership.team` in alert payloads.
- Suppress duplicates within a 10-15 min debounce window.

## Consumer SLO Mapping

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Tie consumer expectations to tiered alert thresholds.

Consumer to tier:

| Consumer            | Tier   | Primary signals                                     |
| ------------------- | ------ | --------------------------------------------------- |
| Live trading        | Gold   | `hot.e2e_latency_ms`, `hot.publish_error_rate`      |
| Risk                | Gold   | `hot.minute_publish_delay_ms`, `patch.backlog_rows` |
| Research (analysis) | Silver | `hot.e2e_latency_ms`, `stream.watermark_lag_ms`     |
| Mining              | Silver | `patch.backlog_rows`, `stream.backpressure_ratio`   |
| Reporting           | Bronze | `hot.publish_error_rate`, `patch.backlog_rows`      |

Tier thresholds (defaults):

| Tier   | P99 e2e latency      | Publish error rate | Patch backlog | Action         |
| ------ | -------------------- | ------------------ | ------------- | -------------- |
| Gold   | > 5s for 3 windows   | > 1% for 2 windows | > 100k rows   | page + degrade |
| Silver | > 15s for 5 windows  | > 2% for 3 windows | > 300k rows   | ticket + tune  |
| Bronze | > 60s for 10 windows | > 5% for 5 windows | > 1M rows     | notify         |

Notes:

- `catalog.tier` selects the default thresholds.
- Override per dataset when business impact is higher or lower.

## Dataset Overrides

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Allow per-dataset SLO adjustments without breaking policy.

Override rules:

- Use `catalog.tier` as the default and override only with approval.
- Overrides must be time-bounded (expiry date) and recorded in audit events.
- Do not lower SLOs for gold datasets without a published remediation plan.

Required metadata for overrides:

- `dataset.id`, `catalog.tier`, `ownership.team`
- `obs.freshness_sla_s` (new target)
- `sla.max_duration_s` (runtime cap)
- `release.version` (scope of change)

Override example (temporary relax):

```yaml
metadata:
  dataset.id: ds://market/minute_rt
  catalog.tier: gold
  obs.freshness_sla_s: 10
  sla.max_duration_s: 600
  ownership.team: platform
  release.version: 2026.1
```

Audit expectations:

- Emit `audit.slo_override_requested` and `audit.slo_override_approved`.
- Record expiry date and rollback plan in the audit payload.
- Revert to tier defaults after the expiry window.

## Audit Payload Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Standardize audit events for SLO overrides and incident actions.

Example payload (override approval):

```json
{
  "event": "audit.slo_override_approved",
  "dataset_id": "ds://market/minute_rt",
  "catalog_tier": "gold",
  "requested_freshness_sla_s": 10,
  "previous_freshness_sla_s": 5,
  "reason": "temporary market data burst",
  "approver": "governance-oncall",
  "expiry": "2026-02-15T00:00:00Z",
  "rollback_plan": "restore tier defaults and backfill 1d",
  "release_version": "2026.1",
  "ownership_team": "platform"
}
```

Checklist (minimum fields):

- `event` name and timestamp
- dataset id and tier
- previous vs new SLOs
- approver + expiry
- rollback plan
- release version and ownership team

## Data Map Status Template

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep the data map aligned with hot path health.

Status update payload (example):

```json
{
  "id": "ds://market/minute_rt",
  "tier": "gold",
  "status": "yellow",
  "reason": "minute publish delay > 5s for 3 windows",
  "freshness_sla_s": 5,
  "freshness_p99_s": 8,
  "quality_pass": true,
  "lineage_coverage_pct": 0.97,
  "last_refresh_ts": "2026-02-10T03:10:00Z",
  "release_version": "2026.1",
  "owner": "platform"
}
```

Update rules:

- Set `status=red` on P1 incidents or `quality.pass=false`.
- Set `status=yellow` during degradation or active backfill.
- Set `status=green` after 3 clean windows and backfill completion.

Cadence:

- Update on each P1/P2 incident, backfill completion, and daily close.

## Dataset Health Score

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Provide a single numeric health signal for dashboards and policy gating.

Inputs (minimum set):

- `hot.e2e_latency_ms` p99 vs `obs.freshness_sla_s`
- `hot.minute_publish_delay_ms` p99 vs `obs.freshness_sla_s`
- `quality.pass` and `quality.error_rate`
- `patch.backlog_rows` vs dataset backlog limit
- `lineage_coverage_pct` or `completeness_pct`

Scoring rubric (default weights):

| Component | Weight | Mapping (0..1)                                                            |
| --------- | ------ | ------------------------------------------------------------------------- |
| Latency   | 0.30   | 1 if p99 \<= SLA, linear to 0 at 2x SLA                                   |
| Freshness | 0.25   | 1 if publish_delay \<= SLA, linear to 0 at 2x SLA                         |
| Quality   | 0.25   | 0 if `quality.pass=false`, else `1 - min(1, error_rate / max_error_rate)` |
| Backlog   | 0.10   | `1 - min(1, backlog_rows / backlog_limit)`                                |
| Coverage  | 0.10   | `lineage_coverage_pct` (or `completeness_pct`)                            |

Score calculation (example):

- `score = round(100 * sum(component * weight), 0)`
- If `quality.pass=false` or PIT invariant fails, force `score=0`.

Status mapping (defaults):

| Tier   | Green | Yellow | Red  |
| ------ | ----- | ------ | ---- |
| Gold   | >= 90 | 75-89  | < 75 |
| Silver | >= 85 | 70-84  | < 70 |
| Bronze | >= 80 | 65-79  | < 65 |

Payload fields (data map update):

```json
{
  "dataset_id": "ds://market/minute_rt",
  "health_score": 92,
  "health_components": {
    "latency": 0.96,
    "freshness": 0.94,
    "quality": 1.0,
    "backlog": 0.88,
    "coverage": 0.98
  },
  "health_status": "green",
  "catalog_tier": "gold",
  "last_refresh_ts": "2026-02-10T03:10:00Z",
  "release_version": "2026.1",
  "ownership_team": "platform"
}
```

Usage rules:

- Use `health_score` for dashboard ranking and override review.
- Tie `health_status` to `status` in the data map; red status triggers P1 or P2 based on tier.
- Dataset owners can override weights only with governance approval.
- If the dataset has no patch tables, drop the backlog component and renormalize weights.


## Health Override Usage (Local)

> **Goal**: Generate and apply health overrides for data map snapshots.

Workflow (minimal):

- Quick path (overrides + snapshot): `python -m tools.data_map.scripts.run_local`
- Serve the local API (optional): `python -m tools.data_map.scripts.run_local --serve --port 8000`
- Manual override flow:
  - Generate overrides: `python -m tools.data_map.scripts.generate_health_overrides`
  - Apply overrides: set `DI_EFFECT_DATA_MAP_HEALTH_PATH` to a JSON/TOML file (for example
    `var/tools/data_map/health_overrides.json`) and run
    `python -m tools.data_map.scripts.generate_snapshot`
- Seed overrides: `examples/governance_and_quality/data_map_health_overrides.sample.toml`

Schema reference:
[Data Map Health Extension (Optional)](../../90_APPENDIX/16_DATA_MAP_HEALTH_EXTENSION_OPTIONAL.md).
Governance anchor:
[Data Map Health Extensions - Hot
Path](../../06_GOVERNANCE_OBSERVABILITY/21_DATA_MAP_HEALTH_EXTENSIONS_HOT_PATH.md).

## Health Alert Routing (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Route alerts based on health status without changing runbook logic.

Routing defaults:

| Status | Score | Example trigger            | Response target               |
| ------ | ----- | -------------------------- | ----------------------------- |
| green  | >= 90 | all SLAs met               | routine monitoring            |
| yellow | 75-89 | P99 near threshold         | acknowledge within 30 minutes |
| red    | < 75  | SLA breach or quality fail | mitigate within 5 minutes     |

Notes:

- Alert thresholds must match the runbook and tier rules.
- `status` is for routing only; mitigation follows the runbook playbook.

## Backlog Limit Baselines

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Define default `backlog_limit_rows` values for patch backlog health scoring.

Defaults (minute_patch):

| Tier   | backlog_limit_rows | Notes                                 |
| ------ | ------------------ | ------------------------------------- |
| Gold   | 100000             | align with P1 patch backlog threshold |
| Silver | 300000             | align with P2 patch backlog threshold |
| Bronze | 1000000            | align with P3 patch backlog threshold |

Rules:

- `backlog_limit_rows` is stored in catalog or data map config, not as a policy key.
- For datasets without patch tables, set `backlog_limit_rows=0` and omit backlog scoring.
- Overrides require the same approval path as SLO overrides and must be time-bounded.

## Sizing Heuristic (Minute Patch)

> **Goal**: Scale `backlog_limit_rows` to dataset size when symbol coverage is known.

Heuristic:

```text
backlog_limit_rows = active_symbols * allowed_backlog_minutes
```

Suggested `allowed_backlog_minutes`:

| Tier   | Minutes | Notes                               |
| ------ | ------- | ----------------------------------- |
| Gold   | 20      | aligns with 5s SLA + fast recovery  |
| Silver | 60      | aligns with P2 patch backlog window |
| Bronze | 200     | best-effort, non-critical           |

Example (5,000 symbols, gold):

```text
backlog_limit_rows = 5000 * 20 = 100000
```

Notes:

- Use `active_symbols` per market or per tenant if isolation is required.
- For non-minute patch tables, use `active_keys * allowed_backlog_windows` where the window matches
  the patch interval.

### Dataset-Class Baselines

> **Goal**: Provide quick defaults by dataset class when symbol coverage is unknown.

Defaults (rows):

| Dataset class    | Gold   | Silver | Bronze  | Notes                                   |
| ---------------- | ------ | ------ | ------- | --------------------------------------- |
| tick/quote patch | 200000 | 600000 | 2000000 | high volume, patch only for late/repair |
| snapshot patch   | 120000 | 360000 | 1200000 | aligns to 1-3 hours of late snapshots   |
| minute patch     | 100000 | 300000 | 1000000 | aligns to tier thresholds               |

Guardrails:

- Do not set `backlog_limit_rows` below the tier thresholds in the alert table.
- For multi-market datasets, use the highest-volume market as the baseline or split by market.
- Re-evaluate quarterly or after a 2x change in `hot.events_per_s`.

## Override Approval Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Ensure overrides are safe, time-bound, and reversible.

Approval checklist:

- Owner request includes impact, scope, and duration.
- `dataset.id`, `catalog.tier`, and `ownership.team` are present.
- New SLOs and runtime caps are defined (`obs.freshness_sla_s`, `sla.max_duration_s`).
- Rollback plan and backfill window are specified.
- Audit events (`audit.slo_override_requested`, `audit.slo_override_approved`) recorded.
- Expiry date set and review scheduled.

Rollback gates:

- Restore tier defaults after expiry or upon P1 breach.
- Run PIT backfill for affected window if needed.
- Update data map status to green after 3 clean windows.

## Escalation Playbook

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Standardize response for hot path incidents.

P1 (SLA breach, publish errors):

1. Page ops + platform; declare incident.
1. Apply degradation ladder step 1-2 immediately.
1. Trigger failover if source or storage errors persist.
1. Notify trading + risk stakeholders within 15 minutes.

P2 (lag or backlog growth):

1. Open ticket; assign platform + data engineering.
1. Tune watermarks, scale consumers, or batch patch writes.
1. Schedule backfill if backlog persists beyond 60 minutes.

P3 (non-critical drift):

1. Notify owner; track in weekly report.
1. Document root cause and prevention steps.

Closure criteria:

- `hot.e2e_latency_ms` p99 back within tier target.
- `hot.publish_error_rate` below threshold.
- Patch backlog cleared or backfill scheduled with evidence.

## Incident Communications

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep stakeholders informed without slowing response.

Initial notice (P1/P2):

- Audience: trading, risk, platform, ops.
- Timing: within 15 minutes of incident start.
- Content: dataset, tier, impact, mitigation step, next update time.

Update cadence:

- P1: every 30 minutes until stable.
- P2: every 2 hours or on state change.
- P3: weekly summary only.

Closure notice:

- Include incident window, root cause summary, and follow-up actions.
- Link to [Data Platform - Operations Runbook - Incident Template
  (Minimal)](../06_INCIDENT_TEMPLATE.md) for the postmortem.

## Degradation Ladder

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Preserve the 5s SLA by reducing hot path work.

Ordered actions:

1. Drop heavy metrics from L1 (keep OHLCV only).
1. Increase watermark for late-event handling.
1. Batch patch writes (reduce patch frequency).
1. Defer L2 enrich and non-critical joins.
1. Trigger L3 backfill and reconcile.

Rules:

- Record each degradation action in the audit sink.
- Roll back degradations only after 3 clean windows.

## Backfill and Reconcile

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Recover correctness without breaking L1 SLA.

Trigger conditions:

- patch backlog exceeds threshold for N windows.
- `quality.pass=false` on hot path outputs.
- late-event volume exceeds the designed patch capacity.

Procedure (minimal):

1. Freeze patch writes for the affected window.
1. Recompute minute bars from tick/quote source for the window.
1. Write patch rows with incremented `patch_version`.
1. Validate `quality.pass` and PIT invariants.
1. Resume patch and update the data map status.

Notes:

- Keep backfill windows small and deterministic.
- Use PIT as the final authority for audit.

## Failover and Resilience

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Avoid single points of failure on the hot path.

Ingestion:

- Multi-source fallback (primary feed + backup transport).
- Consumer groups with N+1 capacity.

Storage:

- DolphinDB cluster redundancy and write retries.
- Raw hot feed archived to object storage for replay.

Orchestration:

- Dagster handles hot path streaming.
- Airflow handles scheduled backfill and reconciliation.

## Daily Checklist

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Keep operations predictable across trading days.

Pre-market:

- Verify ingestion health and offset movement.
- Check DolphinDB cluster capacity and write latency.
- Confirm hot path SLA dashboard is green.

Intraday:

- Watch p99 latency, watermark lag, and patch backlog.
- Apply degradation ladder when needed.
- Keep incident log updated for SLA violations.

Post-market:

- Run backfill for late-event windows.
- Validate PIT checks and data map status.
- Archive hot data per retention policy.

## Ownership and On-Call

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

> **Goal**: Make responsibilities explicit.

Ownership:

- Platform: hot path runtime, policy enforcement, SLA dashboards.
- Data engineering: ingestion pipelines, DolphinDB schemas, backfill.
- Infra/ops: cluster health, network, storage, on-call.
- Research/analysis: data product validation and quality acceptance.

On-call:

- Shared rotation during trading hours.
- P1 pages: ops + platform; P2: data engineering; P3: owner.

## Related References

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Hot Path SLA
  (5s)](../07_HOT_PATH_SLA_RUNBOOK.md)

- [Data Platform - Streaming and Real-time](../../09_STREAMING_REALTIME.md) - streaming and
  real-time

- [Data Platform - PIT and CDC - Operations and
  Recovery](../../05_PIT_CDC/02_OPERATIONS_RECOVERY.md) - PIT recovery

- [Data Platform - Operations Runbook - Reliability and
  Integration](../04_RELIABILITY_INTEGRATION.md) - reliability integration

- [tools/dagster/flows/repo.py](../../../../../../tools/dagster/flows/repo.py) - hot path L1
  skeleton job

- [tools/airflow/dags/hot_path_reconcile_dag.py](../../../../../../tools/airflow/dags/hot_path_reconcile_dag.py)
  \- L3 reconcile + PIT finalize DAG

## Data Platform - Operations Runbook - Hot Path SLA (5s)

- **Index**: [Data Platform Guide](../README.md)
- **Section Index**: [Data Platform - Operations Runbook](README.md)
- **Back**: [Guides Index](../../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../00_INTRO/02_OVERVIEW.md)


## Section Index

This document is split into focused sections:

- [Contents](07_HOT_PATH_SLA_RUNBOOK/01_CONTENTS.md)
- [Scope](07_HOT_PATH_SLA_RUNBOOK/02_SCOPE.md)
- [SLOs and Budget](07_HOT_PATH_SLA_RUNBOOK/03_SLOS_AND_BUDGET.md)
- [Error Budget and Go-No-Go
  (Minimal)](07_HOT_PATH_SLA_RUNBOOK/04_ERROR_BUDGET_AND_GO_NO_GO_MINIMAL.md)
- [Signals and Dashboards](07_HOT_PATH_SLA_RUNBOOK/05_SIGNALS_AND_DASHBOARDS.md)
- [Alert Tiering](07_HOT_PATH_SLA_RUNBOOK/06_ALERT_TIERING.md)
- [Consumer SLO Mapping](07_HOT_PATH_SLA_RUNBOOK/07_CONSUMER_SLO_MAPPING.md)
- [Dataset Overrides](07_HOT_PATH_SLA_RUNBOOK/08_DATASET_OVERRIDES.md)
- [Audit Payload Template](07_HOT_PATH_SLA_RUNBOOK/09_AUDIT_PAYLOAD_TEMPLATE.md)
- [Data Map Status Template](07_HOT_PATH_SLA_RUNBOOK/10_DATA_MAP_STATUS_TEMPLATE.md)
- [Dataset Health Score](07_HOT_PATH_SLA_RUNBOOK/11_DATASET_HEALTH_SCORE.md)
- [Health Alert Routing (Minimal)](07_HOT_PATH_SLA_RUNBOOK/12_HEALTH_ALERT_ROUTING_MINIMAL.md)
- [Backlog Limit Baselines](07_HOT_PATH_SLA_RUNBOOK/13_BACKLOG_LIMIT_BASELINES.md)
- [Override Approval Checklist](07_HOT_PATH_SLA_RUNBOOK/14_OVERRIDE_APPROVAL_CHECKLIST.md)
- [Escalation Playbook](07_HOT_PATH_SLA_RUNBOOK/15_ESCALATION_PLAYBOOK.md)
- [Incident Communications](07_HOT_PATH_SLA_RUNBOOK/16_INCIDENT_COMMUNICATIONS.md)
- [Degradation Ladder](07_HOT_PATH_SLA_RUNBOOK/17_DEGRADATION_LADDER.md)
- [Backfill and Reconcile](07_HOT_PATH_SLA_RUNBOOK/18_BACKFILL_AND_RECONCILE.md)
- [Failover and Resilience](07_HOT_PATH_SLA_RUNBOOK/19_FAILOVER_AND_RESILIENCE.md)
- [Daily Checklist](07_HOT_PATH_SLA_RUNBOOK/20_DAILY_CHECKLIST.md)
- [Ownership and On-Call](07_HOT_PATH_SLA_RUNBOOK/21_OWNERSHIP_AND_ON_CALL.md)
- [Related References](07_HOT_PATH_SLA_RUNBOOK/22_RELATED_REFERENCES.md)

For cross-links and navigation, use the section index above.
