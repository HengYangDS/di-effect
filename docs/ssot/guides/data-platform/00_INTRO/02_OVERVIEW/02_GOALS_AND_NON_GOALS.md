# Goals and Non-Goals

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

| Type      | Items                                                                                                                                                                                                                                     |
| --------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Goals     | Deliver an enterprise data platform DSL with minimal app code; preserve core semantics and stability; integrate broadly via adapters; enforce governance, observability, and auditability; keep Python 3.6-3.13 and reuse mature packages |
| Non-goals | No semantic changes to core Effect/Result/Computation/Injector; no vendor runtime in core; no custom config language in core; no implicit async or parallelism in sync path; no replacement of external orchestrators or storage engines  |
