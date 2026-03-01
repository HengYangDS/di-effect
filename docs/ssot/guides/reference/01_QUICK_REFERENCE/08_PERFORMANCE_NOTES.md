# Performance Notes

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [DI+Effect Framework - Quick Reference](../01_QUICK_REFERENCE.md)

| Optimization            | Notes                                         |
| ----------------------- | --------------------------------------------- |
| Signature cache         | Cached signature analysis (ADR-006)           |
| Progressive compilation | Plan reuse (ADR-013)                          |
| GlobalCache (optional)  | Cross-injector reuse (ADR-016)                |
| Async concurrency       | I/O-bound overlap via AsyncInjector (ADR-010) |
