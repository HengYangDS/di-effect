# 3.5 Gray Release and Dual-Write Strategy (Minimal)

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**:
  [../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md](../02_OTHER_FOCUS_AREAS_RELIABILITY_AND_INTEGRATION.md)

> **Goal**: Reduce release risk by running old and new paths in parallel.

Key takeaways:

- Use dual-write only for high-impact changes.
- Keep the window time-boxed and evidence-driven.
- Compare outputs before full promotion.

| Mode       | Use case             | Exit condition     | Evidence               |
| ---------- | -------------------- | ------------------ | ---------------------- |
| Shadow     | read-only comparison | diff \<= threshold | `diff_report.md`       |
| Dual-write | old + new outputs    | stable window      | `dual_write_report.md` |
| Cutover    | switch primary       | SLA stable         | `release.promoted`     |

Notes:

- Record `schema.version` and `release.version` for both paths.
- Dual-write costs must be time-bound and budgeted.
