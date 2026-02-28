# Data Platform - Source Resilience Cheatsheet

- **Index**: [../README.md](../README.md)
- **Section Index**: [README.md](README.md)
- **Back**: [../../README.md](../../README.md)
- **Spec/Plan/Runner**: [../13_SPEC_PLAN_RUNNER.md](../13_SPEC_PLAN_RUNNER.md)
- **Status**: Active
- **Last Updated**: 2026-02-08
- **Reference map**: [../00_INTRO/02_OVERVIEW.md](../00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu ->
  Yong)

---

## Contents

- [Purpose](#purpose)
- [Minimal Keys](#minimal-keys)
- [Decision Rules (Minimal)](#decision-rules-minimal)
- [Do / Do Not](#do--do-not)
- [Pointers](#pointers)

---

## Purpose

> **Goal**: Give a one-page reference for multi-source failover and degradation.

Use when:

- Primary sources are unstable.
- You need bounded degradation with explicit audit.
- You must keep app-layer changes minimal.

---

## Minimal Keys

| Key                              | Meaning           | Example                      |
| -------------------------------- | ----------------- | ---------------------------- |
| `source.candidates`              | ordered fallbacks | `['s3://raw/orders_backup']` |
| `source.failover.mode`           | failover behavior | `auto`                       |
| `source.degrade.policy`          | degrade strategy  | `last_success`               |
| `source.degrade.max_staleness_s` | max stale output  | `86400`                      |

Notes:

- Key names are defined by the policy registry (`di_effect_data/policy/registry.toml`) (SSOT).
  Appendix A in [../90_APPENDIX.md](../90_APPENDIX/02_APPENDIX_A_POLICY_DSL_METADATA_KEYS.md)
  mirrors the registry for documentation.

---

## Decision Rules (Minimal)

| Condition             | Action                   | Evidence                  |
| --------------------- | ------------------------ | ------------------------- |
| primary unhealthy     | switch to next candidate | audit event + source used |
| no healthy candidates | degrade or fail fast     | `source.degraded` signal  |
| staleness beyond max  | fail fast + page         | freshness breach          |

---

## Do / Do Not

Do:

- Keep fallback sources in the same schema family.
- Emit audit events for failover/degrade decisions.
- Use deterministic merge keys (`backfill.dedup_key`).

Do not:

- Hide degradation without audit.
- Merge sources with incompatible keys or partitions.
- Allow stale output beyond `source.degrade.max_staleness_s`.

---

## Pointers

- Full failover spec:
  [02_SCHEMA_CHECKPOINT.md](02_SCHEMA_CHECKPOINT.md#multi-source-failover-and-degradation-minimal)
- Ops runbook:
  [../07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/19_8_1_SOURCE_FAILOVER_AND_DEGRADATION_MINIMAL.md](../07_OPERATIONS/04_RELIABILITY_INTEGRATION/02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION/19_8_1_SOURCE_FAILOVER_AND_DEGRADATION_MINIMAL.md)
- Acceptance evidence:
  [../90_APPENDIX.md](../90_APPENDIX/19_APPENDIX_Q_INTEGRATION_ACCEPTANCE_CHECKLIST_MINIMUM.md)
- Incident template:
  [../07_OPERATIONS/06_INCIDENT_TEMPLATE.md](../07_OPERATIONS/06_INCIDENT_TEMPLATE.md)
