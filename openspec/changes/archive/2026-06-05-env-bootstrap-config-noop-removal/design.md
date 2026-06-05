# Design: env-bootstrap-config-noop-removal

---

## Decision

The internal bootstrap-safe control kernels accept only options they actually consume while
remaining stdlib-only and safe to run before the prepared CLI runtime exists.

The public Cyclopts `di-effect env` surfaces continue to own shared command-plane controls. That
keeps config/logging behavior centralized in the command runtime instead of pretending the internal
bootstrap kernels apply those settings.

---

## Rejected Alternatives

- Keep no-op compatibility parsing for older direct calls.

  Rejected because direct internal calls are not the governed operator surface, and accepting
  ignored options preserves historical residue as live behavior.

- Remove public command-plane config controls from `di-effect env`.

  Rejected because those controls are real shared command-plane behavior, not bootstrap-kernel
  compatibility residue.
