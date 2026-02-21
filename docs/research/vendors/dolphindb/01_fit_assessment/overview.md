# 01 Overview and Fit: Summary

## DDB-01.01 Executive Summary

- Fit: DolphinDB is a strong centralized quant data platform core; L1 needs low-latency licensing, dedicated resources, and strict watermark/patch control (per DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`).

- L1 hot path: stream tables and time-series engines are viable, but P99 latency and backpressure must be validated.

- L2/L3: unified batch/stream, OLAP/TSDB, and PIT processing align with factor scale and backfills.

- Governance and ecosystem: ACL and SSO are mature; lineage, data map, and quality need external tooling or extensions.

- Ecosystem integration: plugin catalog is broad but requires strict version alignment; Grafana front-end plugin is not maintained, prefer the backend plugin per DDB-03.09 in `docs/research/vendors/dolphindb/sections/03_ecosystem_integrations.md`.

- Next step: run a POC gated on L1/L2/L3 acceptance thresholds and mixed workload behavior (per DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`).

- **Last Updated**: 2026-02-20

______________________________________________________________________

## DDB-01.02 Version Baseline and Sources

- Baseline facts and limits: per DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- Sources: Official documentation and release notes in DDB-90.01 in `docs/research/vendors/dolphindb/sections/90_references.md`.
- Revalidate the baseline on each new release.
- Other versioned references in this research set assume this baseline.
- Python API release notes baseline is 3.0.3, which drops Python 3.6 and 3.7; confirm runtime impact early.
