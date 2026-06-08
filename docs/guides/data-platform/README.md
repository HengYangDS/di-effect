# Data Platform Guide

- **Status**: Active
- **Last Updated**: 2026-04-16
- **Reference map**: [Docs Index](../../README.md)

This directory is the canonical, ordered Data Platform guide.

Each numbered document is the current SSOT entry point for one capability domain. Keep related
domains adjacent in numeric order so the reader can move from contracts -> connectors -> PIT/CDC ->
governance -> operations without cross-jumping through the tree.

Large capability guides such as [connectors](connectors.md), [operations](operations.md),
[PIT/CDC foundations](pit-cdc/foundations.md),
[quant platform blueprint](quant-platform-blueprint.md), and [appendix](appendix.md) use same-named
section folders. Keep the parent Markdown file as the canonical entry point and stable anchor
surface.

## Index

- [Data Platform - Fast Read](#data-platform---fast-read) - one-page orientation
- [Data Platform - Overview](data-platform-overview.md) - positioning, architecture, principles
- [Data Platform - Architecture and
  Contracts](data-platform-overview.md#ultimate-form---end-state-architecture)
  \- boundary, extensibility, contracts
- [Data Platform - DSL Core](dsl.md) - DSL contracts and minimal execution
- [Data Platform - Metadata
  Policy](governance-observability.md#data-quality-observability-catalog-lineage)
  \- metadata rules and validation order
- [Data Platform - Orchestration Adapters](adapters.md) - adapter contracts, parity, mapping
- [Data Platform - Connectors and IO](connectors.md) - connectors and IO (index)
- [Data Platform - PIT and CDC](pit-cdc/foundations.md) - PIT/CDC foundations

**Continued**:

- [Data Platform - Governance and Observability](governance-observability.md) - governance, audit,
  lineage, quality
- [Data Platform - Operations Runbook](operations.md) - operations runbook (index)
- [Data Platform - BI and Consumption](data-platform-overview.md#bi-and-consumption) - BI/semantic
  layer and consumption
- [Data Platform - Streaming and Real-time](data-platform-overview.md#capability-map-full) -
  streaming and real-time
- [Data Platform - Feature Store and ML](data-platform-overview.md#capability-map-full) - feature
  store and ML
- [Data Platform - Data APIs and Sharing](data-platform-overview.md#capability-map-full) - data APIs
  and sharing
- [Data Platform - Integration Recommendations][guide-ecosystem-integration-mechanisms] -
  integration recommendations
- [Data Platform - Ecosystem Integration Mechanisms][guide-ecosystem-integration-mechanisms] -
  mechanism owner map for quant platform ecosystem bridges
- [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) - Spec/Plan/Runner
  architecture and SSOT coverage
- [Data Domain and Business Domain Modeling](data-platform-overview.md#platform-service-map) - data
  and business domain modeling (calendar, symbology, universe, PIT)
- [Reference Services (Calendar, Symbology,
  Universe)](governance-observability.md#reference-services-local)
  \- reference services (calendar, symbology, universe, chains)
- [Data Platform - Quant Blueprint (Centralized, Non-Colo)](quant-platform-blueprint.md) - quant
  platform blueprint (centralized, non-colo)
- [Data Platform - IR Execution Architecture](ir-execution-architecture.md) - IR execution
  architecture and migration

**Continued**:

- [Data Platform - Appendix](appendix.md) - appendices and extended matrices

---

## Canonical Successors

Data platform is the reference scenario for the di-effect architecture. It exercises every layer
(spec -> compile -> plan -> run) and anchors the Tao -> Contracts -> Tools -> Applications narrative
in a concrete, auditable workflow. See [Data Platform - Overview](data-platform-overview.md) for the
map and [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) for the execution
protocol. The overview also captures cross-scenario convergence and the evolution path from data
platform baseline to ML/BI/AI surfaces.

---

## Notes

- Use a single numeric prefix for ordering (`01_`, `02_`, ...); avoid double prefixes.
- Avoid double numeric prefixes in file names (no `01_01_...` or `04_CONNECTORS/04_01_...`).
- Keep neighboring numbers reserved for neighboring capability domains; do not separate tightly
  coupled topics across distant files.
- Prefer one aggregate document per capability domain; split only when a child artifact has an
  independent lifecycle and a clear canonical parent.
- Update this index and reader paths whenever a new document is added.
- Keep cross-links relative and stable.

---

## Example Path Convention

- Use repo-relative local example paths under `var/data/examples/`.
- Do not use `/tmp`, drive-letter paths, or user-home absolute paths in active examples.
- Keep tool runtime state under `var/tools/`; reserve `var/tmp/` for non-canonical scratch only.

---

## Reader Paths

- **Fast read**: [Data Platform - Fast Read](#data-platform---fast-read) ->
  [Data Platform - Overview](data-platform-overview.md) (reference map)
- **DSL author**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - DSL Core](dsl.md) ->
  [Data Platform - Governance and
  Observability](governance-observability.md#data-quality-observability-catalog-lineage)
  -> [SQL and DolphinDB Connector](connectors/sql-and-dolphindb.md)
- **Adapter implementer**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - Orchestration Adapters](adapters.md) ->
  [Data Platform - Multi-Sink Fan-Out PoC][guide-connectors-multi-sink-fan-out-poc]
- **IR architect**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) ->
  [Data Platform - IR Execution Architecture](ir-execution-architecture.md)
- **Platform owner**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - Governance and Observability](governance-observability.md) ->
  [Data Platform - Operations Runbook - Delivery and
  FinOps][guide-operations-data-platform-operations-runbook-delivery-and-finops]
  ->
  [Data Platform - Operations Runbook - Reliability and
  Integration][guide-operations-data-platform-operations-runbook-reliability-and-integration]
- **Quant research (A-share mid/low freq)**: [Data Platform - Overview](data-platform-overview.md)
  ->
  [Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant Scenario][guide-connectors-data-platform-connectors-and-io-a-share-midlow-frequency-quant-scenario]
  -> [Data Platform - PIT and CDC - Foundations](pit-cdc/foundations.md)
- **Ops/on-call**:
  [Data Platform - PIT Operational
  Dashboard](pit-cdc/foundations.md#operational-dashboard---pit-metrics)
  ->
  [Data Platform - Operations Runbook - Performance and
  Backfill][guide-operations-data-platform-operations-runbook-performance-and-backfill]
  ->
  [Data Platform - Operations Runbook - Operational
  Checklist][guide-operations-data-platform-operations-runbook-operational-checklist]
- **BI/analytics**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - BI and Consumption](data-platform-overview.md#bi-and-consumption) ->
  [Data Platform - Governance and Observability](governance-observability.md)
- **Integrations**:
  [Data Platform - Ecosystem Integration Mechanisms][guide-ecosystem-integration-mechanisms] ->
  [Data Platform - Governance and Observability](governance-observability.md)
- **Source resilience**:
  [Data Platform - Source Resilience
  Cheatsheet][guide-connectors-data-platform-source-resilience-cheatsheet]
  ->
  [Data Platform - Operations Runbook - Reliability and
  Integration][guide-operations-data-platform-operations-runbook-reliability-and-integration]
- **Incident response**:
  [Data Platform - Operations Runbook - Incident Template
  (Minimal)][guide-operations-data-platform-operations-runbook-incident-template-minimal]
- **Domain modeling**:
  [Data Platform - Platform Service Map](data-platform-overview.md#platform-service-map) ->
  [Data Platform - PIT and CDC - Foundations](pit-cdc/foundations.md)
- **CSV options**: [CSV Options and Dialect Model](connectors.md#csv-options-and-dialect-model) ->
  [Data Platform - DSL Core](dsl.md)
- **Reference services**:
  [Reference Services (Calendar, Symbology,
  Universe)](governance-observability.md#reference-services-local)
  -> [Data Platform - Platform Service Map](data-platform-overview.md#platform-service-map)

Back: [Guides Index](../README.md)

---

## Data Platform - Fast Read

One-page orientation now lives in this guide entry point, with current routes to overview,
execution, and capability coverage.

Quick links:

- [What this guide is](#data-platform-guide)
- [Minimal flow](#reader-paths)
- [Priority roadmap (batch-first, PIT
  required)][guide-data-platform-overview-execution-roadmap-quant-platform-batch-first-pit-required]
- [Where to go next](#section-index)

---

## Data Platform - Overview

This historical anchor is preserved for existing guide, ADR, and planning links.

Key routes:

- [Overview Contents](data-platform-overview.md#overview-contents)
- [Foundations and Constraints](data-platform-overview.md#foundations-and-constraints)
- [Execution Roadmap - Quant Platform (Batch First, PIT
  Required)][guide-data-platform-overview-execution-roadmap-quant-platform-batch-first-pit-required]
- [Capability Map (Full)](data-platform-overview.md#capability-map-full)
- [Data Platform - Architecture and
  Contracts](data-platform-overview.md#ultimate-form---end-state-architecture)

---

## Platform Architecture - Overview

Detailed boundary, architecture, extensibility, and contract sections are consolidated in
[Data Platform - Overview](data-platform-overview.md).

---

## Architecture Overview

See [Data Platform - Ultimate Form][guide-data-platform-ultimate-form].

---

## Extensibility Contract

See [Data Platform - Unified Substrate][guide-data-platform-unified-substrate].

---

## Resolved Questions - Logic

See
[Data Platform - Runtime Semantics
Alignment](data-platform-overview.md#runtime-semantics-alignment).

---

## Section Index

Use the extracted section indexes for detailed navigation:

- [Data Platform - Overview](data-platform-overview.md#overview-contents)
- [Data Platform - Ultimate Form][guide-data-platform-ultimate-form]

[guide-connectors-data-platform-connectors-and-io-a-share-midlow-frequency-quant-scenario]: connectors.md#data-platform---connectors-and-io---a-share-midlow-frequency-quant-scenario
[guide-connectors-data-platform-source-resilience-cheatsheet]: connectors.md#data-platform---source-resilience-cheatsheet
[guide-connectors-multi-sink-fan-out-poc]: connectors.md#data-platform---multi-sink-fan-out-poc
[guide-data-platform-overview-execution-roadmap-quant-platform-batch-first-pit-required]: data-platform-overview.md#execution-roadmap---quant-platform-batch-first-pit-required
[guide-data-platform-ultimate-form]: data-platform-overview.md#ultimate-form---end-state-architecture
[guide-data-platform-unified-substrate]: data-platform-overview.md#unified-substrate-shared-contracts
[guide-ecosystem-integration-mechanisms]: ecosystem-integration-mechanisms.md
[guide-operations-data-platform-operations-runbook-delivery-and-finops]: operations.md#data-platform---operations-runbook---delivery-and-finops
[guide-operations-data-platform-operations-runbook-incident-template-minimal]: operations.md#data-platform---operations-runbook---incident-template-minimal
[guide-operations-data-platform-operations-runbook-operational-checklist]: operations.md#data-platform---operations-runbook---operational-checklist
[guide-operations-data-platform-operations-runbook-performance-and-backfill]: operations.md#data-platform---operations-runbook---performance-and-backfill
[guide-operations-data-platform-operations-runbook-reliability-and-integration]: operations.md#data-platform---operations-runbook---reliability-and-integration
