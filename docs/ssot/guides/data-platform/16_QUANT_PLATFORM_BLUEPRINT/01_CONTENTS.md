# Contents

- **Status**: Active

- **Last Updated**: 2026-02-28

- **Reference map**: [../16_QUANT_PLATFORM_BLUEPRINT.md](../16_QUANT_PLATFORM_BLUEPRINT.md)

- [Scope and Inputs](#scope-and-inputs)

- [Architecture Assessment](#architecture-assessment)

- [Core Value and Design Highlights](#core-value-and-design-highlights)

- [Enterprise Value](#enterprise-value)

- [Quant Scenario Fit (Pros and Cons)](#quant-scenario-fit-pros-and-cons)

- [Target Architecture](#target-architecture)

- [Data Flow and Storage](#data-flow-and-storage)

- [Serving Strategy and Consumer SLAs](#serving-strategy-and-consumer-slas)

- [Data Tiering and Retention](#data-tiering-and-retention)

- [Dataset Scale Plan (200 -> 1000)](#dataset-scale-plan-200---1000)

- [Retention and Cost Envelope](#retention-and-cost-envelope)

- [Hot Path (5s) and Patch Semantics](#hot-path-5s-and-patch-semantics)

- [Hot Path Metadata Template](#hot-path-metadata-template)

- [L2/L3 Metadata Templates](#l2l3-metadata-templates)

- [PIT Backfill Run Template](#pit-backfill-run-template)

- [PIT Backfill Acceptance Gates](#pit-backfill-acceptance-gates)

- [DolphinDB DDL (Hot Path)](#dolphindb-ddl-hot-path)

- [Orchestration Skeletons (Hot and Cold)](#orchestration-skeletons-hot-and-cold)

- [Governance, Lineage, Data Map (Definitions)](#governance-lineage-data-map-definitions)

- [Multi-Tenancy and Access Control](#multi-tenancy-and-access-control)

- [Field-Level Redaction Matrix](#field-level-redaction-matrix)

- [SLA Runbook and Degradation](#sla-runbook-and-degradation)

- [Concrete Examples (Framework in Action)](#concrete-examples-framework-in-action)

- [Team Plan (12 to 15, No Leader)](#team-plan-12-to-15-no-leader)

- [Team With Agents and Frontier Tech](#team-with-agents-and-frontier-tech)

- [Cost Model (First-Tier, Top Quant)](#cost-model-first-tier-top-quant)

- [Next Steps](#next-steps)

---
