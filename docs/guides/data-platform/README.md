# Data Platform Guide

- **Status**: Active
- **Last Updated**: 2026-03-27
- **Reference map**: [Data Platform Overview](#data-platform---overview)

This directory is the canonical, ordered Data Platform guide.

Each numbered document is the current SSOT entry point for one capability domain. Keep related
domains adjacent in numeric order so the reader can move from contracts -> connectors -> PIT/CDC ->
governance -> operations without cross-jumping through the tree.

Large capability guides such as [connectors](connectors.md), [operations](operations.md),
[PIT/CDC](pit-cdc.md), [quant platform blueprint](quant-platform-blueprint.md), and
[appendix](appendix.md) use same-named section folders. Keep the parent Markdown file as the
canonical entry point and stable anchor surface.

## Index

- [Data Platform - Fast Read](data-platform-fast-read.md) - one-page orientation
- [Data Platform - Overview](data-platform-overview.md) - positioning, architecture, principles
- [Data Platform - Architecture and Contracts](platform-architecture-and-contracts.md) - boundary,
  extensibility, contracts
- [Data Platform - DSL Core](dsl.md) - DSL contracts and minimal execution
- [Data Platform - Metadata Policy](metadata-policy.md) - metadata rules and validation order
- [Data Platform - Orchestration Adapters](adapters.md) - adapter contracts, parity, mapping
- [Data Platform - Connectors and IO](connectors.md) - connectors and IO (index)
- [Data Platform - PIT and CDC](pit-cdc.md) - PIT/CDC (index)

**Continued**:

- [Data Platform - Governance and Observability](governance-observability.md) - governance, audit,
  lineage, quality
- [Data Platform - Operations Runbook](operations.md) - operations runbook (index)
- [Data Platform - BI and Consumption](bi-consumption.md) - BI/semantic layer and consumption
- [Data Platform - Streaming and Real-time](streaming-realtime.md) - streaming and real-time
- [Data Platform - Feature Store and ML](feature-store-ml.md) - feature store and ML
- [Data Platform - Data APIs and Sharing](data-apis-sharing.md) - data APIs and sharing
- [Data Platform - Integration Recommendations](integration-recommendations.md) - integration
  recommendations
- [Data Platform - Ecosystem Integration Mechanisms][ref-1] - mechanism owner map for quant platform
  ecosystem bridges
- [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) - Spec/Plan/Runner
  architecture and SSOT coverage
- [Data Domain and Business Domain Modeling](domain-modeling.md) - data and business domain modeling
  (calendar, symbology, universe, PIT)
- [Reference Services (Calendar, Symbology, Universe)](reference-services.md) - reference services
  (calendar, symbology, universe, chains)
- [Data Platform - Quant Blueprint (Centralized, Non-Colo)](quant-platform-blueprint.md) - quant
  platform blueprint (centralized, non-colo)
- [Data Platform - IR Execution Architecture](ir-execution-architecture.md) - IR execution
  architecture and migration

**Continued**:

- [Data Platform - Appendix](appendix.md) - appendices and extended matrices

---

## Reference Scenario

Data platform is the reference scenario for the di-effect architecture. It exercises every layer
(spec -> compile -> plan -> run) and anchors the Tao -> Contracts -> Tools -> Applications narrative
in a concrete, auditable workflow. See [Data Platform - Overview](data-platform-overview.md) for the
map and [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) for the execution
protocol. The overview also captures cross-scenario convergence and the evolution path from data
platform baseline to ML/BI/AI surfaces.

---

## Organization Rules (Minimal)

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

- **Fast read**: [Data Platform - Fast Read](data-platform-fast-read.md) ->
  [Data Platform - Overview](data-platform-overview.md) (reference map)
- **DSL author**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - DSL Core](dsl.md) -> [Data Platform - Metadata Policy](metadata-policy.md) ->
  [Data Platform - Connectors and IO - SQL and DolphinDB][ref-2]
- **Adapter implementer**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - Orchestration Adapters](adapters.md) ->
  [Data Platform - Connectors and IO - Distributed Compute][ref-3]
- **IR architect**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - Spec/Plan/Runner Architecture](spec-plan-runner.md) ->
  [Data Platform - IR Execution Architecture](ir-execution-architecture.md)
- **Platform owner**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - Governance and Observability](governance-observability.md) ->
  [Data Platform - Operations Runbook - Platform Baseline][ref-4] ->
  [Data Platform - Operations Runbook - Reliability and Integration][ref-5]
- **Quant research (A-share mid/low freq)**: [Data Platform - Overview](data-platform-overview.md)
  -> [Data Platform - Connectors and IO - A-Share Mid/Low-Frequency Quant Scenario][ref-6] ->
  [Data Platform - PIT and CDC - PIT for A-Share Fundamentals (Three Statements)][ref-7]
- **Ops/on-call**: [Data Platform - PIT and CDC - Operations and Recovery][ref-8] ->
  [Data Platform - Operations Runbook - Performance and Backfill][ref-9] ->
  [Data Platform - Operations Runbook - Operational Checklist][ref-10]
- **BI/analytics**: [Data Platform - Overview](data-platform-overview.md) ->
  [Data Platform - BI and Consumption](bi-consumption.md) ->
  [Data Platform - Governance and Observability](governance-observability.md)
- **Integrations**: [Data Platform - Integration Recommendations](integration-recommendations.md) ->
  [Data Platform - Governance and Observability](governance-observability.md)
- **Source resilience**: [Data Platform - Source Resilience Cheatsheet][ref-11] ->
  [Data Platform - Operations Runbook - Reliability and Integration][ref-12]
- **Incident response**: [Data Platform - Operations Runbook - Incident Template (Minimal)][ref-13]
- **Domain modeling**: [Data Domain and Business Domain Modeling](domain-modeling.md) ->
  [Data Platform - PIT and CDC - Foundations][ref-14]
- **CSV options**: [CSV Options and Dialect Model](connectors.md#csv-options-and-dialect-model) ->
  [Data Platform - DSL Core](dsl.md)
- **Reference services**:
  [Reference Services (Calendar, Symbology, Universe)](reference-services.md) ->
  [Data Domain and Business Domain Modeling](domain-modeling.md)

Back: [Guides Index](../README.md)

---

## Data Platform - Fast Read

One-page orientation moved to [Data Platform - Fast Read](data-platform-fast-read.md).

Quick links:

- [What this guide is](data-platform-fast-read.md#what-this-guide-is)
- [Minimal flow](data-platform-fast-read.md#minimal-flow)
- [Priority roadmap (batch-first, PIT required)][ref-15]
- [Where to go next](data-platform-fast-read.md#where-to-go-next)

---

## Data Platform - Overview

Positioning, first principles, roadmap, and capability coverage moved to
[Data Platform - Overview](data-platform-overview.md).

Key routes:

- [Overview Contents](data-platform-overview.md#overview-contents)
- [Foundations and Constraints](data-platform-overview.md#foundations-and-constraints)
- [Execution Roadmap - Quant Platform (Batch First, PIT Required)][ref-16]
- [Capability Map (Full)](data-platform-overview.md#capability-map-full)
- [Data Platform - Architecture and Contracts](platform-architecture-and-contracts.md)

---

## Platform Architecture - Overview

Detailed boundary, architecture, extensibility, and contract sections moved to
[Data Platform - Architecture and Contracts](platform-architecture-and-contracts.md).

---

## Architecture Overview

See [Data Platform - Architecture and Contracts][ref-17].

---

## Extensibility Contract

See [Data Platform - Architecture and Contracts][ref-18].

---

## Resolved Questions - Logic

See [Data Platform - Architecture and Contracts][ref-19].

---

## Section Index

Use the extracted section indexes for detailed navigation:

- [Data Platform - Overview](data-platform-overview.md#overview-contents)
- [Data Platform - Architecture and Contracts][ref-20]

[ref-1]: ecosystem-integration-mechanisms.md
[ref-10]: operations.md#data-platform---operations-runbook---operational-checklist
[ref-11]: connectors.md#data-platform---source-resilience-cheatsheet
[ref-12]: operations.md#data-platform---operations-runbook---reliability-and-integration
[ref-13]: operations.md#data-platform---operations-runbook---incident-template-minimal
[ref-14]: pit-cdc.md#data-platform---pit-and-cdc---foundations
[ref-15]: data-platform-fast-read.md#priority-roadmap-batch-first-pit-required
[ref-16]: data-platform-overview.md#execution-roadmap---quant-platform-batch-first-pit-required
[ref-17]: platform-architecture-and-contracts.md#architecture-overview
[ref-18]: platform-architecture-and-contracts.md#extensibility-contract
[ref-19]: platform-architecture-and-contracts.md#resolved-questions---logic
[ref-2]: connectors.md#data-platform---connectors-and-io---sql-and-dolphindb
[ref-20]: platform-architecture-and-contracts.md#section-index
[ref-3]: connectors.md#data-platform---connectors-and-io---distributed-compute
[ref-4]: operations.md#data-platform---operations-runbook---platform-baseline
[ref-5]: operations.md#data-platform---operations-runbook---reliability-and-integration
[ref-6]: connectors.md#data-platform---connectors-and-io---a-share-midlow-frequency-quant-scenario
[ref-7]: pit-cdc.md#data-platform---pit-and-cdc---pit-for-a-share-fundamentals-three-statements
[ref-8]: pit-cdc.md#data-platform---pit-and-cdc---operations-and-recovery
[ref-9]: operations.md#data-platform---operations-runbook---performance-and-backfill
