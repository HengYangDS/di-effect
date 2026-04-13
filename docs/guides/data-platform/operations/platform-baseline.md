# Data Platform - Operations Runbook - Platform Baseline

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Operations](../operations.md)
- **Back**: [Operations](../operations.md)

## Contents

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)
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

______________________________________________________________________

## Platform KPIs and SLOs

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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
- Tier-based expectations are defined in [Tier-to-Threshold Matrix
  (Minimal)](../appendix.md#tier-to-threshold-matrix-minimal).

______________________________________________________________________

## SLI/SLA Dashboard Template (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

- Use [Data Platform - Operations Runbook - Hot Path SLA (5s)](hot-path-sla-5s.md) for L1
  latency thresholds.
- Keep panels tagged by `catalog.tier` and `ownership.team`.

______________________________________________________________________

## Tier-Based Overrides (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

> **Goal**: Provide tier-specific defaults without expanding policy surface.

| Tier   | Freshness SLA (`obs.freshness_sla_s`) | Quality profile | Volume bounds (`obs.volume.*`) | Notes                |
| ------ | ------------------------------------- | --------------- | ------------------------------ | -------------------- |
| Gold   | `3600` (1 hour)                       | `strict`        | tighter bounds                 | customer-facing KPIs |
| Silver | `14400` (4 hours)                     | `standard`      | normal bounds                  | internal analytics   |
| Bronze | `86400` (24 hours)                    | `basic`         | loose bounds                   | exploratory/low risk |

Notes:

- Apply overrides by `catalog.tier`.
- Defaults align with [Default Thresholds (Minimal)](../appendix.md#default-thresholds-minimal).
- Tier-to-signal mapping lives in [Tier-to-Threshold Matrix
  (Minimal)](../appendix.md#tier-to-threshold-matrix-minimal).

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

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

______________________________________________________________________

## Unified Resource Policy - Compute + IO

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

## Workload Classification and Scheduling (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

## Tenant Migration and Merge

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

## Script Registry and Promotion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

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
- The registry at [`resources/registry/resources.json`](../../../../resources/registry/resources.json) maps URIs to immutable `sha256:` content ids.
- Release locks in [`resources/locks/release.lock.json`](../../../../resources/locks/release.lock.json) pin hashes for reproducible runs.
- External or partner packs are added via [`resources/pack-sources.toml`](../../../../resources/pack-sources.toml) or `DI_EFFECT_PACKS_ROOTS`.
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

______________________________________________________________________

## Script Hash Pinning and Rollback

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

## Script Registry Contract - Minimal

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

## Integration Rollout Runbook (Minimal)

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

- Use [Integration Acceptance Checklist
  (Minimum)](../appendix.md#integration-acceptance-checklist-minimum) as the acceptance checklist.
- Reference [Data Platform - Integration Recommendations](../integration-recommendations.md)
  for landing
  templates.
- Use [Canary and Rollback Template
  (Minimal)](../appendix.md#canary-and-rollback-template-minimal) for canary/rollback template.

______________________________________________________________________

## RACI - Registry, Orchestration, Runtime

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform - Operations Runbook - Platform
  Baseline](platform-baseline.md)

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

______________________________________________________________________

## Data Platform - Operations Runbook - Performance and Backfill

Complete section: [Data Platform - Operations Runbook - Performance and Backfill](platform-baseline-performance-and-backfill.md).
