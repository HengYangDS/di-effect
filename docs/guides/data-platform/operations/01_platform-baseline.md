# Data Platform - Operations Runbook - Platform Baseline

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

---

## Contents

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

- [Platform KPIs and SLOs](#platform-kpis-and-slos)

- [SLI/SLA Dashboard Template (Minimal)](#slisla-dashboard-template-minimal)

- [Tier-Based Overrides (Minimal)](#tier-based-overrides-minimal)

- [Data Map SLA and Refresh
  Cadence](#data-map-sla-and-refresh-cadence)

- [Data Map SLA Exceptions](#data-map-sla-exceptions)

- [Unified Resource Policy - Compute + IO](#unified-resource-policy---compute--io)

- [Workload Classification and Scheduling
  (Minimal)](#workload-classification-and-scheduling-minimal)

- [Tenant Migration and Merge](#tenant-migration-and-merge)

- [Script Registry and Promotion](#script-registry-and-promotion)

**Continued**:

- [Script Hash Pinning and Rollback](#script-hash-pinning-and-rollback)
- [Script Registry Contract - Minimal](#script-registry-contract---minimal)
- [Integration Rollout Runbook (Minimal)](#integration-rollout-runbook-minimal)
- [RACI - Registry, Orchestration, Runtime](#raci---registry-orchestration-runtime)

---

## Platform KPIs and SLOs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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
  [Tier-to-Threshold Matrix (Minimal)](../appendix.md#tier-to-threshold-matrix-minimal)).

---

## SLI/SLA Dashboard Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

- Use [Data Platform - Operations Runbook - Hot Path SLA (5s)](07_hot-path-sla-5s.md) for L1
  latency thresholds.
- Keep panels tagged by `catalog.tier` and `ownership.team`.

---

## Tier-Based Overrides (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

> **Goal**: Provide tier-specific defaults without expanding policy surface.

| Tier   | Freshness SLA (`obs.freshness_sla_s`) | Quality profile | Volume bounds (`obs.volume.*`) | Notes                |
| ------ | ------------------------------------- | --------------- | ------------------------------ | -------------------- |
| Gold   | `3600` (1 hour)                       | `strict`        | tighter bounds                 | customer-facing KPIs |
| Silver | `14400` (4 hours)                     | `standard`      | normal bounds                  | internal analytics   |
| Bronze | `86400` (24 hours)                    | `basic`         | loose bounds                   | exploratory/low risk |

Notes:

- Apply overrides by `catalog.tier`.
- Defaults align with Default Thresholds (Minimal) (see
  [Default Thresholds (Minimal)](../appendix.md#default-thresholds-minimal)).
- Tier-to-signal mapping lives in Tier-to-Threshold Matrix (Minimal) (see
  [Tier-to-Threshold Matrix (Minimal)](../appendix.md#tier-to-threshold-matrix-minimal)).

---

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

---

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

---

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

---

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

---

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

---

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

---

## Unified Resource Policy - Compute + IO

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

## Workload Classification and Scheduling (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

## Tenant Migration and Merge

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

## Script Registry and Promotion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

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

---

## Script Hash Pinning and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

## Script Registry Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

## Integration Rollout Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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
  (Minimum)](../appendix.md#integration-acceptance-checklist-minimum)).
- Reference [Data Platform - Integration Recommendations](../integration-recommendations.md)
  for landing
  templates.
- Use Canary and Rollback Template (Minimal) for canary/rollback template (see
  [Canary and Rollback Template
  (Minimal)](../appendix.md#canary-and-rollback-template-minimal)).

---

## RACI - Registry, Orchestration, Runtime

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](#data-platform---operations-runbook---platform-baseline)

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

---

## Data Platform - Operations Runbook - Performance and Backfill

### Contents

- [Performance and Robustness](#performance-and-robustness)
- [Connection Pool, Parallelism, and Resource
  Management](#connection-pool-parallelism-and-resource-management)
- [Backfill, Partitioning, Checkpoint, Retry](#backfill-partitioning-checkpoint-retry)

---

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

---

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

---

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
