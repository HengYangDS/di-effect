# 16 Advanced Optimizations: Script Versioning

## 16.4 Script and UDF Versioning

Goal: reproducible logic across scripts and UDFs.

Governance:

- Bind script libraries to data versions (`schema.version`).
- Generate `script_version` and change notes per release.
- Critical UDFs require replay and regression tests.

Release flow (recommended):

1. Develop/review/regression.
2. Canary rollout with baseline comparison.
3. Production release with rollback window.
