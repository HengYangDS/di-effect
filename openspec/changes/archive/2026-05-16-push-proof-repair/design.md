# Design: push-proof-repair

---

## Context

The strict branch-publication bypass keeps proof active, so the repair must make the governed proof
lane pass without widening bypass scope or weakening checks. The failures were contract drift, not a
branch-policy problem.

---

## Decisions

- Keep command-result inspection centralized by using `command_exit_code()` for subprocess return
  status access outside the boundary accessor module.
- Treat transition profile command references as operator-facing proof guidance. Repo-owned example
  execution is routed through `di-effect repo workflow examples --example ...` so the public command
  plane remains the executable surface.
- Treat the observability optional dependency mismatch as release-train metadata drift. The shared
  optional catalog is updated to match the package metadata instead of weakening the registry test.

---

## Validation

- Focused tests cover the command-result language guard, tracked execution-boundary check,
  transition profile template output, and observability integration registry.
- Full fast pytest verifies the same surface the failed pre-push run exercised.
