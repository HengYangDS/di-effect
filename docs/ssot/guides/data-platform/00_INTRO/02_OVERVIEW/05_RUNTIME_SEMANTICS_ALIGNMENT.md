# Runtime Semantics Alignment

- **Status**: Active

- **Last Updated**: 2026-03-01

- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

- Result carries business failures; exceptions carry platform failures (ADR-023/ADR-028).

- Computation is a policy wrapper and delegates execution to Injector; adapters never execute
  business logic.

- Dependency resolution happens inside step execution (Injector/AsyncInjector), not in orchestrator
  DAG construction.

- Adapters must preserve Result/exception boundaries and must not reclassify errors.

- Hooks emit data-only payloads; logging/exporters remain outside core (ADR-011/ADR-027).
