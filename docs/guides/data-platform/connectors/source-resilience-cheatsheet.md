# Data Platform - Source Resilience Cheatsheet

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Index**: [Data Platform Guide](../README.md)
- **Reference map**: [Connectors](../connectors.md)
- **Back**: [Connectors](../connectors.md)

## Contents

- [Purpose](#purpose)
- [Minimal Keys](#minimal-keys)
- [Decision Rules (Minimal)](#decision-rules-minimal)
- [Do / Do Not](#do--do-not)
- [Pointers](#pointers)

______________________________________________________________________

## Purpose

> **Goal**: Give a one-page reference for multi-source failover and degradation.

Use when:

- Primary sources are unstable.
- You need bounded degradation with explicit audit.
- You must keep app-layer changes minimal.

______________________________________________________________________

## Minimal Keys

| Key                              | Meaning           | Example                      |
| -------------------------------- | ----------------- | ---------------------------- |
| `source.candidates`              | ordered fallbacks | `['s3://raw/orders_backup']` |
| `source.failover.mode`           | failover behavior | `auto`                       |
| `source.degrade.policy`          | degrade strategy  | `last_success`               |
| `source.degrade.max_staleness_s` | max stale output  | `86400`                      |

Notes:

- Key names are defined by the policy registry
  ([packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml](../../../../packages/di-effect-data/src/di_effect_data/pkgdata/policy/registry.toml))
  (SSOT).
  Policy DSL - Metadata Keys in [Policy DSL - Metadata
  Keys](../appendix.md#policy-dsl---metadata-keys)
  mirrors the registry for documentation.

______________________________________________________________________

## Decision Rules (Minimal)

| Condition             | Action                   | Evidence                  |
| --------------------- | ------------------------ | ------------------------- |
| primary unhealthy     | switch to next candidate | audit event + source used |
| no healthy candidates | degrade or fail fast     | `source.degraded` signal  |
| staleness beyond max  | fail fast + page         | freshness breach          |

______________________________________________________________________

## Do / Do Not

Do:

- Keep fallback sources in the same schema family.
- Emit audit events for failover/degrade decisions.
- Use deterministic merge keys (`backfill.dedup_key`).

Do not:

- Hide degradation without audit.
- Merge sources with incompatible keys or partitions.
- Allow stale output beyond `source.degrade.max_staleness_s`.

______________________________________________________________________

## Pointers

- Full failover spec:
  [Multi-source Failover and Degradation
  (Minimal)](distributed-compute.md#multi-source-failover-and-degradation-minimal)
- Ops runbook:
  [Source Failover and Degradation
  (Minimal)](../operations.md#source-failover-and-degradation-minimal)
- Acceptance evidence:
  [Integration Acceptance Checklist
  (Minimum)](../appendix.md#integration-acceptance-checklist-minimum)
- Incident template:
  [Data Platform - Operations Runbook - Incident Template
  (Minimal)](../operations.md#data-platform---operations-runbook---incident-template-minimal)
