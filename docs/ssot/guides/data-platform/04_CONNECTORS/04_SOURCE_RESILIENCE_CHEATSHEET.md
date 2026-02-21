# Data Platform - Source Resilience Cheatsheet

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu -> Yong)

______________________________________________________________________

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

- Key names are defined by the policy registry (`di_effect_data/policy/registry.toml`) (SSOT). Appendix A in [../90_APPENDIX.md](../90_APPENDIX.md#appendix-a-policy-dsl---metadata-keys) mirrors the registry for documentation.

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

- Full failover spec: [02_SCHEMA_CHECKPOINT.md](02_SCHEMA_CHECKPOINT.md#multi-source-failover-and-degradation-minimal)
- Ops runbook: [../07_OPERATIONS/04_RELIABILITY_INTEGRATION.md](../07_OPERATIONS/04_RELIABILITY_INTEGRATION.md#81-source-failover-and-degradation-minimal)
- Acceptance evidence: [../90_APPENDIX.md](../90_APPENDIX.md#appendix-q-integration-acceptance-checklist-minimum)
- Incident template: [../07_OPERATIONS/06_INCIDENT_TEMPLATE.md](../07_OPERATIONS/06_INCIDENT_TEMPLATE.md)
