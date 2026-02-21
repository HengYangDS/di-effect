# 16 Advanced Optimizations: Script Versioning

- **Last Updated**: 2026-02-20

______________________________________________________________________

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
