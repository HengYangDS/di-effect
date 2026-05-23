# Code Change Implementation Reference

---

## Scope Checklist

- Target paths are mostly under [`packages/`](../../../packages/), command-plane entries,
  [`tests/`](../../../tests/), [`examples/`](../../../examples/README.md), or
  [`tools/`](../../../tools/README.md).
- Generated outputs are routed to `var/` only.
- Package boundary changes are explicit and justified.
- New Python files are scaffolded or normalized into the module-layout contract before checks.
- New public API surfaces are registered to an owning public API surface.
- Concrete modules outside approved compatibility boundaries omit `__all__` and Exports sections.
- Cross-package usage calls public semantic leaves, not `_private` attributes through imports.

---

## Python Module Governance Loop

```bash
# Optional scaffold front door; use only when --help resolves in this worktree.
di-effect repo scaffold module --help
di-effect repo scaffold module <repo-relative-path.py>

# Required normalization/check loop for new or changed governed modules.
di-effect repo normalize module-layout --apply --changed-only
di-effect repo check layout governed-python --changed-only
di-effect repo check layout python-blank-lines --changed-only
di-effect repo check layout module-layout --changed-only --no-cache
di-effect repo check governance public-api-registry
di-effect repo check boundaries private-symbol-access --changed-only
di-effect repo check governance public-private-alias-boundary
di-effect repo check governance exception-budget --base HEAD
```

---

## Gate Selection Matrix

| Change type                      | Minimum checks                                                                                                                                                                                                                                                                   | Hardened checks                                  |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------ |
| Single-module code edit          | `di-effect test run --fast`                                                                                                                                                                                                                                                      | `di-effect test run`                             |
| Multi-module/package code edit   | `di-effect test changed --working-tree-scope`                                                                                                                                                                                                                                    | `di-effect test run`                             |
| Public API / architecture impact | `di-effect policy run --profile fast-cached --working-tree-scope`                                                                                                                                                                                                                | `di-effect policy run --profile full-cached`     |
| CI / architecture graph behavior | `di-effect repo architecture graphs --skip-likec4` + `di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job architecture`                                                                                                                                               | Re-run after a local commit boundary             |
| Tooling/lint/type changes        | `di-effect repo check quality mypy --no-daemon` + `di-effect repo check quality ruff check packages tests examples tools docs conftest.py sitecustomize.py` + `di-effect repo check quality ruff format --check packages tests examples tools docs conftest.py sitecustomize.py` | Add `di-effect policy run --profile full-cached` |

---

## Canonical Commands

```bash
# Full cached policy gate
di-effect policy run --profile full-cached

# Changed-only cached policy gate
di-effect policy run --profile fast-cached --working-tree-scope

# Default tests
di-effect test run

# Fast tests
di-effect test run --fast

# Changed tests
di-effect test changed --working-tree-scope

# Architecture graph CI drift
di-effect repo architecture graphs --skip-likec4
di-effect ci gitlab-local --pipeline-file .gitlab-ci.yml --job architecture

# Type/lint/format checks
di-effect repo check quality mypy --no-daemon
di-effect repo check quality ruff check packages tests examples tools docs conftest.py sitecustomize.py
di-effect repo check quality ruff format --check packages tests examples tools docs conftest.py sitecustomize.py
```

---

## Stop Conditions

- Scope is ambiguous across unrelated packages and no clear task split exists.
- Public API or architecture contract is changing without SSOT/ADR alignment.
- The required environment for meaningful validation is unavailable and no safe fallback exists.
- A public command referenced by the change cannot import or show `--help`.
- `di-effect repo scaffold module --help` fails and no safe manual skeleton can be normalized.
