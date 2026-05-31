---
apply: always
---

# Python Implementation

Use this rule for Python code paths such as `packages/**`, `tests/**`,
[`conftest.py`](../../conftest.py), and [`sitecustomize.py`](../../sitecustomize.py).

This file is a thin adapter for JetBrains AI Assistant. Canonical repo instructions stay in
[`AGENTS.md`](../../AGENTS.md) and the linked Python/layout surfaces below.

---

## Canonical sources

- Read [`AGENTS.md`](../../AGENTS.md) first.
- Follow authority order from [`rules/agents/agents.md`](../../rules/agents/agents.md).
- Use [`rules/guidelines.md`](../../rules/guidelines.md) and
  [`docs/guides/reference/repo-layout.md`](../../docs/guides/reference/repo-layout.md) for
  engineering and layout constraints.

---

## Working expectations

- Keep package boundaries intact. Extension-only behavior stays in extension packages unless SSOT
  says otherwise.
- Prefer `di-effect ...`, run configurations, and tracked gates over ad-hoc commands.
- Update tests with behavior changes instead of leaving validation implicit.
- Python 3.12 is the active runtime floor; do not add compatibility wrappers, split-authority shims,
  or lower-version exception budgets.
- Treat `.idea/`, `var/`, caches, and generated outputs as non-authority surfaces unless the task
  explicitly targets them.
