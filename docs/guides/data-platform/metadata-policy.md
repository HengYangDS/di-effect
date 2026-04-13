# Data Platform - Metadata Policy

- **Index**: [Data Platform Guide](README.md)
- **Back**: [Guides Index](../README.md)
- **Spec/Plan/Runner**: [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md)
- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](README.md#data-platform---overview)

## Contents

- [Signals vs Metadata Keys (Canonical)](#signals-vs-metadata-keys-canonical)
- [Script Parameter Contract and Binding](#script-parameter-contract-and-binding)
- [Resource URI Enforcement Checklist](#resource-uri-enforcement-checklist)
- [Config Overrides and Validation Order](#config-overrides-and-validation-order)
- [Runtime Policy Evaluation Order](#runtime-policy-evaluation-order)
- [Caching, Resources, SLA, Schema, Retention,
  Governance](#caching-resources-sla-schema-retention-governance)
- [Config, YAML Overrides, Secrets](#config-yaml-overrides-secrets)

Notes:

- Policy keys are defined by the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml)) (SSOT);
  [Policy DSL - Metadata
  Keys](appendix.md#policy-dsl---metadata-keys)
  is the documentation mirror; CI lints strictly and runtime preserves unknown keys.
- When `inputs/outputs` include `ds://` datasets, `dataset.id` + `release.version` are required;
  `dataset.*` mirrors `catalog.*` + `governance.*` ([SSOT-21](../reference/runbook-registry.md)).
- `ds://` is a logical dataset identifier for metadata and lineage; use `dfs://` only for DolphinDB
  database paths (for example `ddb.database`).
- `memmap.*` keys apply when `source.type=memmap` or `sink.type=memmap` and require `source.path` or
  `sink.path`.

______________________________________________________________________

## Signals vs Metadata Keys (Canonical)

> **Goal**: Keep policy keys separate from runtime signals.

Key takeaways:

- Metadata keys are validated against the policy registry (SSOT); unknown keys warn at runtime and
  are preserved.
- Signals (metrics/events) are emitted by adapters and hooks; they are not metadata keys.
- `script.hash` is a script registry/audit field, not a policy metadata key.
- Use policy keys for thresholds (`obs.*`, `sla.*`) and signals for observation (`quality.pass`,
  `data.freshness.s`).
- The signal dictionary lives in [Signal Dictionary
  (Minimal)](appendix.md#signal-dictionary-minimal); keep names stable and adapter-emitted.

______________________________________________________________________

## Script Parameter Contract and Binding

> **Goal**: Make script inputs explicit and safe across environments.

Key takeaways:

- Parameters merge in a fixed order.
- Unknown parameters are rejected in CI.
- Runtime context is explicit and minimal.

| Script Type | Contract Keys | Binding Source                   | Notes                       |
| ----------- | ------------- | -------------------------------- | --------------------------- |
| SQL         | `sql.params`  | runtime context + YAML overrides | Defaults from schedule time |
| DolphinDB   | `ddb.params`  | runtime context + YAML overrides | Use named parameters        |

Rules:

- `sql.params` and `ddb.params` merge in order (code defaults -> YAML overrides -> runtime context).
- Unknown parameters are rejected in CI and warned in prod.
- Parameter schemas live in `scripts-repo/schemas`.
- Validation belongs to adapters.
- Runtime context includes `schedule_time`, `run_id`, and `partition.key`.

______________________________________________________________________

## Resource URI Enforcement Checklist

> **Goal**: Enforce `resource.uri`-only scripts and remove deprecated path keys without breaking
> runs.

1. Inventory pipelines using deprecated script path metadata keys (CI gate `check_script_literals`
   fails).
1. Register scripts in resource packs and add `resource.uri` (use `res://<pack>/<path>@<version>`).
1. Set `resource.type=sql` or `resource.type=ddb` and remove deprecated keys.
1. Update YAML overrides and runtime metadata to pass `resource.uri`; keep
   `sql.params`/`ddb.params`.
1. Run `python -m scripts.checks.check_script_literals` and `python -m scripts.run.run_policy`
   via [scripts/checks/check_script_literals.py](../../../scripts/checks/check_script_literals.py)
   and [scripts/run/run_policy.py](../../../scripts/run/run_policy.py).
1. Verify strict resource resolution is enabled by default; pack-relative fallbacks are removed.
1. Canary a run and verify `di-effect resources resolve` points at the expected file.
1. Remove deprecated file paths from tracked example scripts and
   [`docs/guides/usage/code-examples.md`](../usage/code-examples.md), then update script
   registry references.
1. Confirm no deprecated script path keys remain in pipelines, overrides, or docs.

______________________________________________________________________

## Config Overrides and Validation Order

> **Goal**: Provide a single precedence model for all env overrides.

Key takeaways:

- Code is the SSOT for graph structure.
- YAML overrides environment settings only.
- Runtime overrides never change topology.

| Order | Source          | Scope                                | Validation               |
| ----- | --------------- | ------------------------------------ | ------------------------ |
| 1     | Code defaults   | graph, step functions, base metadata | type check + policy lint |
| 2     | YAML overrides  | `source.*`, `sink.*`, metadata       | schema + semantic lint   |
| 3     | Runtime context | schedule, event payload, run params  | adapter validation       |

Notes:

- Unknown keys are warnings in prod and errors in CI.
- Runtime overrides must not change graph structure.

______________________________________________________________________

## Runtime Policy Evaluation Order

> **Goal**: Keep enforcement deterministic and auditable.

Key takeaways:

- Authn and RBAC run before ABAC.
- Governance checks run before resource limits.
- Denies are explicit and logged.

Order:

1. Authentication (principal resolution).
1. RBAC check (role -> action -> resource).
1. ABAC check (env, catalog.owner, catalog.tier, governance.classification, governance.region).
1. Governance checks (redaction, allowlist).
1. Resource limits (pool, concurrency, SLA).

Notes:

- Fail closed on missing policies.
- Emit `decision=deny` with reason code.

______________________________________________________________________

## Caching, Resources, SLA, Schema, Retention, Governance

> **Goal**: Provide operational controls without core coupling.

Key takeaways:

- Resource policies are metadata-driven and adapter-mapped.
- Schema and retention are explicit and auditable.
- Governance settings prevent PII leakage by design.

Policy mapping:

| Policy            | Keys                                                            | Notes                                                                                                                                                     |
| ----------------- | --------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Cache             | `cache.*`                                                       | Keys include partition + schema version. Stores are injected via DI and live outside core.                                                                |
| Resources         | `resource.*`                                                    | In `StepSpec.metadata`. Map to Airflow pools/priority; Dagster resources/run tags; Prefect work pools/concurrency; DolphinScheduler queues/worker groups. |
| Workload          | `workload.class`                                                | Scheduling class; map to queue policies and throttles.                                                                                                    |
| SLA               | `sla.max_duration_s` (+ notify/severity)                        | In pipeline/step metadata. Map to Airflow SLA callbacks and Dagster/Prefect alerts.                                                                       |
| Schema            | `schema.*`                                                      | Use Pandera or PyArrow objects externally; compatibility is stored for audit.                                                                             |
| BI                | `bi.*`                                                          | Semantic model/metrics metadata for BI consumption; adapters publish to catalog/semantic layers.                                                          |
| Retention         | `lifecycle.*`                                                   | Applies to `outputs`. Archive before delete when `archive_uri` is set; enforce via storage/catalog adapters.                                              |
| Source resilience | `source.candidates`, `source.failover.mode`, `source.degrade.*` | Ordered fallback + bounded degradation; adapter-owned and auditable.                                                                                      |
| Governance        | `governance.*`                                                  | Classification and redaction. Never log raw PII; use safe encoding + redaction on outputs/logs.                                                           |

Notes:

- Redis cache/checkpoint backends are protocol-based; keep metadata as `redis` for Redis-compatible
  engines (for example, Dragonfly).

Minimal governance and workload keys (minimal):

| Key                         | Purpose               | Notes                            |
| --------------------------- | --------------------- | -------------------------------- |
| `workload.class`            | scheduling class      | `hot`, `interactive`, `batch`    |
| `governance.classification` | data classification   | drives redaction + export rules  |
| `governance.redact_keys`    | field-level redaction | applied by adapters              |
| `governance.legal_hold`     | legal hold flag       | blocks purge and deletion        |
| `governance.region`         | data residency        | used for cross-region sync       |
| `lifecycle.retention_days`  | retention policy      | archive before delete            |
| `lifecycle.archive_uri`     | archive destination   | required for long-term retention |

Notes:

- Use `workload.class` with `resource.queue` and `resource.concurrency`.
- Keep legal hold decisions in audit logs.
- Resource resolution is strict by default; pack-relative lookups are not supported.

______________________________________________________________________

## Config, YAML Overrides, Secrets

> **Goal**: Keep config external and typed; allow env overrides without moving logic out of code.

Format policy:

- TOML is the authoring format for SSOT config, manifests, and pack metadata.
- JSON is reserved for generated or machine-consumed artifacts (registries, locks, schemas).
- YAML is limited to environment overlays and runtime overrides, not SSOT.

Typed config (example):

```python
from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure


def unwrap_result(result: Result) -> object:
    if isinstance(result, Failure):
        raise result.error
    return result.value
```

Rules:

- YAML is a config source, not a DSL.
- Use it for `source.*`, `sink.*`, and metadata overrides.
- Keep step functions and graph edges in code for type safety.

```yaml
pipeline:
  name: orders_etl
  metadata:
    trigger.type: event
    trigger.source: dataset
    trigger.event: ds://orders_raw
steps:
  - name: extract_orders
    source:
      type: rdbms
      resource.uri: res://di-effect/examples/sql/postgres/examples/orders/orders_extract@v1
      sql.dialect: postgres
  - name: load_orders
    sink:
      type: duckdb
      database: var/data/examples/warehouse.duckdb
      table: orders
      mode: append
```

Multi-source override (YAML, minimal):

```yaml
steps:
  - name: extract_orders
    source:
      type: rdbms
      resource.uri: res://di-effect/examples/sql/postgres/examples/orders/orders_primary@v1
      sql.dialect: postgres
      source.candidates:
        - s3://raw/orders_backup
      source.failover.mode: auto
      source.degrade.policy: last_success
      source.degrade.max_staleness_s: 86400
```

Precedence:

| Order | Source            | Purpose                                           |
| ----- | ----------------- | ------------------------------------------------- |
| 1     | Code defaults     | SSOT for graph and step functions                 |
| 2     | YAML overrides    | Environment-specific `source.*`/`sink.*`/metadata |
| 3     | Runtime overrides | Orchestrator context and per-run values           |

Note: Policy conflict precedence is centralized in [Policy Conflict
Resolution](appendix.md#policy-conflict-resolution); avoid ad-hoc rules in adapters.

Notes:

- Config loading is optional and outside core (ADR-021).
- Use pydantic v1 or marshmallow for validation.
- Use `yaml.safe_load` only and validate YAML with typed schemas.
- Keep secrets in env or secret managers, not YAML.
- Secrets should be injected via providers and never stored in `PipelineSpec.metadata` or logs.
- Rotate credentials and audit access outside the pipeline.
- Source resilience patterns: see
  [Data Platform - Source Resilience Cheatsheet](connectors.md#data-platform---source-resilience-cheatsheet).
