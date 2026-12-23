---
subject: di-effect:docs:guides:data-platform
role: index
state: canonical
relations:
  part_of: ../README.md
---

# Data Platform Guide

Guides for the data-platform kit: declaring pipelines, connecting sources and sinks, projecting
pipelines for orchestrators, and describing data for catalogs and lineage. Start with the overview.

## Pages

- [Overview](data-platform-overview.md): what the kit is, how a pipeline moves through it, and which
  capabilities exist, are examples only, or are targets.
- [DSL Core](dsl.md): declaring a pipeline, validation, the step helpers.
- [Spec, Plan, Runner](spec-plan-runner.md): the compile and run protocol.
- [Orchestration Adapters](adapters.md): compilation for Airflow, Dagster, Prefect and
  DolphinScheduler.
- [Connectors and IO](connectors.md): connector kinds, the IO runner, connection factories.
- [Governance and Observability](governance-observability.md): quality checks, the data map
  snapshot, catalog and lineage payloads, redaction, audit events, telemetry.
- [IR Execution Architecture](ir-execution-architecture.md): the pipeline IR, its hashes and the
  audit envelope.
- [DuckLake Research Zone](ducklake-research-zone.md): the lake's `raw`, `curated` and `research`
  namespaces, the one writer of each table, the export and raw manifests, pinned reads and refused
  write conflicts, and the research factors derived from curated bars.
- [Archive Lake](archive-lake.md): the frozen read-only archive of a warehouse dataset in Parquet,
  its manifest, and the reconciliation that reports a disagreeing partition without changing it.
- [Ecosystem Integration Mechanisms](ecosystem-integration-mechanisms.md): which package integrates
  which external system.
- [Quant Blueprint](quant-platform-blueprint.md): a target design for a quant data platform.
- [Domain and Contract](domain-and-contract.md): the reference objects, the merged `DatasetContract`,
  claims with corrections, verdicts and evidence, and the two-source compare and gate.
- [Lake Pins and Expiry](lake-pins-and-expiry.md): the cut vector and run manifest, the pin
  registry and shared lock, the keep-set expiry job, fail-closed pinned reads, the row-level
  `as_of` contract check and the T3 snapshot-scale baseline.
- [Orchestration IR and Resource Projection](orchestration-and-resource-projection.md): the
  orchestration IR declarations, the Kubernetes partition Pod shell, the backfill budget and the
  Dagster execution of an export pipeline.
- [Appendix](appendix.md): the rules applied to the metadata keys. The keys themselves are listed in
  the policy registry,
  [`registry.toml`](../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml).

## Directories

- [Connector pages](connectors/README.md): SQL and DolphinDB, and two worked examples.
- [Operations](operations/README.md): governance practice, hot-path targets, an incident template.
- [PIT and CDC](pit-cdc/foundations.md): change events, the zipper merge and checkpoints.

Back: [Guides Index](../README.md)
