---
subject: di-effect:guides:data-platform:governance-observability
role: explanation
state: active
relations:
  part_of: README.md
---

# Data Platform - Governance and Observability

This page describes what the product does today for data quality, the data map snapshot, catalog
and lineage payloads, redaction, audit events and telemetry. The code is in `di-effect-data`
(`quality`, `artifacts.snapshots`), `di-effect-governance` and `di-effect-observability`.

The kit describes data; it does not enforce access. The repository owner decided on 2026-11-15
that the access decision and the role projection of the data map leave the product. Redaction and
the audit-event builder are helpers for records and payloads. Neither is access control.

[DR-0050](../../decisions/dr-0050-data-platform-companion-services.md) selects the companion
services: OpenMetadata as the data map, OpenLineage as the lineage standard, OpenTelemetry as the
telemetry surface. It lists the defects of today's emitters and plugin, and what leaves. The code
has not changed yet; the sections below say where a defect applies.

---

## Data Quality

`di_effect_data.quality` holds the checks. A `DataQualityCheck` has a name, a predicate and a
message; `run_quality_checks(data, checks)` evaluates every check and returns one
`ValidationReport` with an issue for each failed check. It does not stop at the first failure.

| Built-in name | Factory                | Checks                                             |
| ------------- | ---------------------- | -------------------------------------------------- |
| `row_count`   | `check_row_count`      | the row count lies between a minimum and a maximum |
| `schema`      | `check_schema_columns` | the expected columns are present                   |
| `drift_psi`   | `check_drift_psi`      | population stability index against a reference     |
| `drift_ks`    | `check_drift_ks`       | Kolmogorov-Smirnov distance against a reference    |

`resolve_quality_checks(names, params=...)` in `di_effect_data.quality.builtin` turns names into
checks and raises `ValueError` for an unknown name.

`run_great_expectations_checks` in `di_effect_data.quality.engines` runs a list of expectations
through Great Expectations when the extra `di-effect-data[great_expectations]` is installed.

```python
from di_effect_data.quality.builtin import check_row_count
from di_effect_data.quality.definitions import run_quality_checks

report = run_quality_checks([{"order_id": 1}], [check_row_count(min_rows=2)])
assert [issue.key for issue in report.issues] == ["row_count"]
```

The metadata keys `quality.checks`, `quality.severity`, `quality.profile`, `obs.freshness_sla_s`,
`obs.volume.*` and `obs.drift.*` are registered in the [policy registry][registry-policy]. The
registry validates their names and types. No pipeline runner reads `quality.checks` to run checks
for a step: a step calls the functions above itself, as
[`quality_lineage.py`][example-quality-lineage] does.

---

## Data Map Snapshot

`build_data_map_snapshot(specs, ...)` in `di_effect_data.artifacts.snapshots.data_map` builds a
mapping from pipeline specs. It crawls nothing: every fact comes from the specs or from
`dataset_overrides`.

- `datasets`: one entry per dataset name found in the steps' `inputs` and `outputs`, with `id`,
  `owner` (from `catalog.owner`, else `ownership.team`), `tier` (from `catalog.tier`), `schema`,
  `inputs`, `outputs`, and `classification` and `region` when the metadata has
  `governance.classification` and `governance.region`.
- `lineage`: one edge per input and output pair of a step, with the pipeline and step names.
- `snapshot_time`, and `release_version` when one is known.

The same module has `index_data_map_snapshot`, `filter_data_map_snapshot` (by owner, tier, region,
classification or text), `diff_data_map_snapshots`, `compute_data_map_impact` (every dataset
downstream of one) and `compute_data_map_upstream`.

```python
from di_effect_core.markers.injection import Param
from di_effect_data.artifacts.snapshots.data_map import build_data_map_snapshot
from di_effect_data.artifacts.snapshots.data_map import compute_data_map_impact
from di_effect_data.pipeline.dsl.steps import pipeline
from di_effect_data.pipeline.dsl.steps import step

Rows = list[dict[str, object]]


@step(outputs=("ds://demo/raw",))
def extract() -> Rows:
    return [{"order_id": 1}]


@step(inputs=("ds://demo/raw",), outputs=("ds://demo/clean",))
def clean(rows: Param[Rows]) -> Rows:
    return rows


spec = (
    pipeline(
        "orders",
        metadata={
            "dataset.id": "ds://demo/clean",
            "release.version": "v1",
            "catalog.owner": "data-platform",
            "catalog.tier": "gold",
        },
    )
    .steps(extract, clean)
    .build()
)
snapshot = build_data_map_snapshot([spec])
assert compute_data_map_impact(snapshot, "ds://demo/raw") == ("ds://demo/clean",)
```

`build_monitoring_snapshot` in `di_effect_data.artifacts.snapshots.monitoring` computes
`data.cdc.lag_s`, `pit.merge.latency_s`, `run.failure_rate` and stream batch figures from values
the caller passes in. It reads no monitoring system.

`export_mermaid(spec)` in `di_effect_data.pipeline.plan.render` returns the step graph of a spec as
Mermaid text.

---

## Catalog Payloads

`di_effect_governance.catalog` has three small types: `DataAssetRef` (name, version, owner, tags,
metadata), `CatalogEntry` (an asset with a description, a schema and metadata) and `Catalog`, an
in-memory register with `register`, `get` and `list_entries`.

Two emitters turn a `CatalogEntry` into a payload:

| Function                           | Result                                                                                       |
| ---------------------------------- | -------------------------------------------------------------------------------------------- |
| `build_openmetadata_table_payload` | a flat table mapping with a fully qualified name built from service, database, schema, table |
| `emit_openmetadata_table`          | builds that payload and passes it to a client the caller supplies or the SDK creates         |
| `build_datahub_catalog_payload`    | a mapping with a dataset URN, platform, environment, owner, tags and schema                  |
| `emit_datahub_catalog`             | builds that payload and passes it to a DataHub emitter                                       |

Neither emitter has run against a real service. DR-0050 records that the OpenMetadata payload does
not match the create-table request that the server documents, and that the DataHub emitter and
its extra leave. Use the payload builders to inspect what would be sent; do not rely on the emit
functions against a server.

The extras are `di-effect-governance[openmetadata]` and `di-effect-governance[datahub]`. The
aggregate extra `all` leaves `openmetadata` out, because its distribution cannot be installed
together with the other extras.

---

## Lineage Events

`di_effect_governance.lineage.openlineage` builds and emits OpenLineage run events:

- `openlineage_dataset(asset, namespace=..., name=..., facets=...)` builds one dataset entry.
- `openlineage_run_event(event_type, run_id=..., job_name=..., inputs=..., outputs=..., ...)`
  builds the event as a mapping. `job_namespace` and `producer` default to `di-effect`;
  `dataset_namespace` defaults to `default`. An `ir_envelope` is attached as the run facet `ir`.
- `emit_openlineage_event(event, client=...)` rebuilds the mapping as the SDK's run event and
  emits it through an OpenLineage client. Without a `client` it creates the SDK's default client,
  which reads its transport from the environment (for example `OPENLINEAGE_URL`). The SDK
  requires a UUID run id and a known event type.

Install the client with `di-effect-governance[openlineage]`.

This is the one emitter proved against a real service: `tests/services/lineage` emits a
`COMPLETE` event and reads the job back from Marquez. The [lineage stack][tools-lineage] starts
Marquez; `uv run nox -s services` starts the stack, runs the test and removes the stack.

Pass a real datasource namespace as `dataset_namespace`. DR-0050 records that the default
placeholder is accepted by Marquez and cannot be mapped to a service by OpenMetadata.

---

## Redaction and Audit Events

Four modules of `di_effect_governance` are involved:

- `policy/redaction.py`: `redact_record` and `redact_records` replace the values of the named
  keys with a mask (default `***`) and return new mappings. `redact_from_metadata` takes the keys
  from the metadata key `governance.redact_keys`.
- `policy/audit.py`: `build_audit_event(action, actor=..., asset=..., ...)` returns a mapping with
  `action`, `actor`, `asset`, `timestamp` and, when given, `run_id`, `ir` and `metadata`. It
  builds the event; it does not store or send it.
- `policy/access.py`: `AccessPolicy` holds ordered deny and allow rules over role, tier,
  classification, region and environment, and `evaluate` returns an `AccessDecision`.
  `evaluate_access` reads tier, classification and region from pipeline metadata. Only the
  data-map view below and the examples call it; no reader, writer or runner of the product
  consults it.
- `lineage/data_map.py`: `build_data_map_view` filters a snapshot for one of the roles `viewer`,
  `owner` and `auditor`, optionally through an `AccessPolicy`, and returns the view with one
  `data_map.view` audit event per dataset when an actor is given.

`policy/access.py` and the role projection in `build_data_map_view` are the parts that
[DR-0051](../../decisions/dr-0051-the-kit-describes-data-and-does-not-enforce-access.md) removes
from the product: the kit describes data and does not enforce access. Redaction and the audit
builder are utilities for the kit's own output, not access control.

---

## Telemetry

`di-effect-observability` has two hook plugins. Both listen to the core hook events
(`di.resolve.start`, `di.resolve.end`, `di.resolve.error`, `di.computation.start`,
`di.computation.end`, and for OpenTelemetry also `di.scope.enter` and `di.scope.exit`). The hook
contract is in [DR-0027](../../decisions/dr-0027-hook-contracts.md).

| Plugin                | Extra     | Emits                                                                                                                                            |
| --------------------- | --------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `MetricsPlugin`       | `metrics` | Prometheus counters `di_dependency_calls`, `di_computation_calls`; histograms `di_dependency_duration_ms`, `di_computation_duration_ms`          |
| `OpenTelemetryPlugin` | `otel`    | spans for resolution, computation and scope; counters `di.resolve.count`, `di.resolve.slow`, `di.resolve.error`; histogram `di.resolve.duration` |

- Neither plugin starts a server or configures an exporter. The application exposes the
  Prometheus registry and configures the OpenTelemetry exporter
  ([DR-0015](../../decisions/dr-0015-opentelemetry.md)).
- DR-0050 records three defects of the OpenTelemetry plugin, proved against the real SDK: it stays
  disabled until the application imports the trace module, its spans never nest, and its event
  for a slow dependency is lost.
- The repository has no monitoring stack. DR-0050 selects an OpenTelemetry Collector as the
  future proof.

---

## Examples

Each example is a module that returns a payload; run it with `python -m <module>` from the
repository root.

| Example                                                 | Shows                                                |
| ------------------------------------------------------- | ---------------------------------------------------- |
| [`quality_lineage.py`][example-quality-lineage]         | built-in checks, a data map snapshot, lineage edges  |
| [`catalog_access.py`][example-catalog-access]           | a snapshot, a role view, catalog payloads, one event |
| [`datahub_integration.py`][example-datahub-integration] | DataHub payloads, built without a server             |
| [`compliance.py`][example-compliance]                   | redaction, access decisions and audit events         |
| [`pipeline_monitoring.py`][example-pipeline-monitoring] | a monitoring snapshot                                |
| [`hot_path_health.py`][example-hot-path-health]         | health figures added to a data map snapshot          |

An example writes its files under `var/artifacts/e2e/`, or under the directory named in
`DI_EFFECT_E2E_ARTIFACTS_DIR`. The example tests are
[`tests/integration/examples/test_examples_smoke.py`][test-smoke] and
[`tests/integration/data_platform/test_data_platform_examples.py`][test-examples].

[example-catalog-access]: ../../../examples/data_platform/governance/catalog_access.py
[example-compliance]: ../../../examples/data_platform/governance/compliance.py
[example-datahub-integration]: ../../../examples/data_platform/governance/datahub_integration.py
[example-hot-path-health]: ../../../examples/data_platform/observability/hot_path_health.py
[example-pipeline-monitoring]: ../../../examples/data_platform/observability/pipeline_monitoring.py
[example-quality-lineage]: ../../../examples/data_platform/governance/quality_lineage.py
[registry-policy]: ../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml
[test-examples]: ../../../tests/integration/data_platform/test_data_platform_examples.py
[test-smoke]: ../../../tests/integration/examples/test_examples_smoke.py
[tools-lineage]: ../../../tools/lineage/README.md
