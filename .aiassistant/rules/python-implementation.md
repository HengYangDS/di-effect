---
apply: always
---

# Python Implementation

Use this rule for Python code paths such as `packages/**`, `scripts/**`, `tests/**`,
[`conftest.py`](../../conftest.py), and [`sitecustomize.py`](../../sitecustomize.py).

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

- Prefer repo scripts, run configurations, and tracked gates over ad-hoc commands.
- Update tests with behavior changes instead of leaving validation implicit.
- Preserve Python 3.6 compatibility where repo policy still requires it; do not assume IDE support
  replaces CLI compatibility gates.

- Treat `.idea/`, `var/`, caches, and generated outputs as non-authority surfaces unless the task
  explicitly targets them.
