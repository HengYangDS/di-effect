# Runbook: Architecture + Analysis

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Overview](../../data-platform/00_INTRO/02_OVERVIEW.md) (Dao -> Fa -> Shu ->
  Yong)
- **Back**: [Runbook Registry](../05_RUNBOOK_REGISTRY.md)
- **Up**: [Runbooks Index](README.md)

---

## Architecture + Analysis

| ID      | Command                                                           | Purpose                               | Outputs                                       | Notes                                                                                                                                                                             |
| ------- | ----------------------------------------------------------------- | ------------------------------------- | --------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| RUN-43  | `python -m scripts.run.run_import_linter`                         | Import boundary checks                | stdout                                        | Uses `.config/lint/python/import-linter.ini`; cache in `var/cache/import-linter`; add `--contract` to scope.                                                                      |
| RUN-44  | `python -m scripts.run.run_grimp -- di_effect_core`               | Import graph export (JSON + optional) | `var/artifacts/diagrams/grimp/`               | Add `--mermaid <path>` or `--graphviz <path>`; cache in `var/cache/grimp`.                                                                                                        |
| RUN-45  | `python -m scripts.run.run_pyreverse -- di_effect_core`           | Package/class diagrams (Mermaid)      | `var/artifacts/diagrams/pyreverse/`           | Default format is Mermaid (`--format mmd`); requires pylint.                                                                                                                      |
| RUN-46  | `python -m scripts.run.run_pydeps -- packages/di-effect-core/src` | Module dependency graph (DOT)         | `var/artifacts/diagrams/pydeps/pydeps.dot`    | Use `--render` to emit SVG/PNG; `--max-bacon` limits depth.                                                                                                                       |
| RUN-47  | `python -m scripts.run.run_pyan -- packages/di-effect-core/src`   | Call graph export (DOT/SVG/HTML)      | `var/artifacts/diagrams/pyan/`                | Use `--format svg` or `--format html` to render.                                                                                                                                  |
| RUN-48  | `python -m scripts.run.run_bandit`                                | Security static analysis              | stdout                                        | Defaults to `packages/`; use `--targets scripts` for script scans.                                                                                                                |
| RUN-49  | `python -m scripts.run.run_pip_audit`                             | Dependency vulnerability audit        | stdout                                        | Requires network access to advisories; add `--timeout` or `--progress-spinner off` for slow networks; add `--changed-only` + `--base/--head` to skip when dependencies unchanged. |
| RUN-49A | `python -m scripts.run.run_docstr_coverage`                       | Docstring coverage                    | `var/reports/quality/docstr-coverage.txt`     | Uses `.config/lint/python/docstr-coverage.yaml`.                                                                                                                                  |
| RUN-50  | `python -m scripts.run.run_architecture_graphs`                   | Architecture graph pack               | `var/artifacts/diagrams/` + summary JSON      | Runs LikeC4, Import Linter, Grimp, Pydeps, Pyan, Pyreverse; add `--continue-on-error` to keep going; add `--changed-only` + `--base/--head` to skip when no relevant changes.     |
| RUN-50A | `python -m scripts.run.run_public_api_inventory`                  | Public API inventory                  | `var/reports/architecture/api-inventory.json` | Defaults to core/compat/stdlib; add `--targets` to extend; add `--changed-only` + `--base/--head` to skip when no relevant changes.                                               |

---
