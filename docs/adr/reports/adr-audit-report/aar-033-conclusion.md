---
Status: stable
Date: 2026-04-14
---

# ADR Audit Report: Conclusion

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [ADR: Audit Report - di-effect-core End State](../../adr-index.md)

The optimal balance is a minimal, deterministic core (five-layer runtime, Result and Effect as the
only FP abstractions) with explicit DI contracts and strong testability, while delegating breadth
and integration to extension packages. Field metaphors are removed, compatibility is centralized in
di-effect-compat, and pipeline/orchestration are extension-only with strict metadata governance and
parity checks.
