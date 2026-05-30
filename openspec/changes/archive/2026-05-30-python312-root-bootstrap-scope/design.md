# Design: Python 3.12 Root Bootstrap Scope Closure

---

## Decision

`repo_path_bootstrap.py` is a root bootstrap surface, not an incidental helper. It is imported by
startup hooks and direct entrypoints before the normal package command plane is fully available, so
it must be governed by the same Python 3.12 modernization lane as `conftest.py`, `sitecustomize.py`,
packages, hooks, tests, and tools.

The implementation stays mechanical:

- use `list[...]` and `T | None` in `repo_path_bootstrap.py`;
- import `Sequence` from `collections.abc`;
- include `repo_path_bootstrap.py` in default and strict Ruff scopes.

## Boundary

This change does not add bootstrap behavior, wrappers, aliases, or compatibility shims. It only
closes the governance gap between the declared root bootstrap modernization contract and the actual
lint scope.
