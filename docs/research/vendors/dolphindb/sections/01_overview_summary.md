# 01 Overview and Fit: Summary

## 1.1 Executive Summary

- Fit: DolphinDB is a strong centralized quant data platform core; L1 needs low-latency licensing, dedicated resources, and strict watermark/patch control (see 7.5).
- L1 hot path: stream tables and time-series engines are viable, but P99 latency and backpressure must be validated.
- L2/L3: unified batch/stream, OLAP/TSDB, and PIT processing align with factor scale and backfills.
- Governance and ecosystem: ACL/SSO are mature; lineage/data map/quality need external tooling or extensions.
- Next step: run a POC gated on L1/L2/L3 acceptance thresholds and mixed workload behavior (see 7.5).

## 1.2 Version Baseline and Sources

- Server version: 3.00.4 (Release date: 2025-09-05).
- Compatibility level: Level 2 (compatible with 3.00.3).
- Milestones: CEP in 3.00.0; Streaming SQL in 3.00.4.
- Sources: Official documentation and release notes (see References).
