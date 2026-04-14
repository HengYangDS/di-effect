---
Status: stable
Date: 2026-04-14
---

# Advanced Optimizations: Script Versioning

- **Status**: Active
- **Last Updated**: 2026-04-14
- **Reference map**: [Docs Index](../../../README.md)


- **Last Updated**: 2026-02-20

## DDB-16.04 Script and UDF Versioning

Goal: reproducible logic across scripts and UDFs.

Governance:

- Bind script libraries to data versions (`schema.version`).
- Generate `script_version` and change notes per release.
- Critical UDFs require replay and regression tests.

Release flow (recommended):

1. Develop/review/regression.
1. Canary rollout with baseline comparison.
1. Production release with rollback window.