# 01 Overview and Fit: Summary

## DDB-01.01 Executive Summary

- Fit: DolphinDB is a strong centralized quant data platform core; L1 needs low-latency licensing, dedicated resources, and strict watermark/patch control (see DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`).
- L1 hot path: stream tables and time-series engines are viable, but P99 latency and backpressure must be validated.
- L2/L3: unified batch/stream, OLAP/TSDB, and PIT processing align with factor scale and backfills.
- Governance and ecosystem: ACL/SSO are mature; lineage/data map/quality need external tooling or extensions.
- Next step: run a POC gated on L1/L2/L3 acceptance thresholds and mixed workload behavior (see DDB-07.05 in `docs/research/vendors/dolphindb/sections/07_poc_acceptance_metrics.md`).

## DDB-01.02 Version Baseline and Sources

- Baseline facts and limits: see DDB-01.09 in `docs/research/vendors/dolphindb/sections/01_version_facts.md`.
- Sources: Official documentation and release notes (see References).
- Revalidate the baseline on each new release.
- Other versioned references in this research set assume this baseline.
