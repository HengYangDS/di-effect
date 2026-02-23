# CI + Pre-commit Acceleration

## Date

2026-02-23

---

## Summary

- Parallelize CLI smoke checks and add optional timeout/version flags.
- Consolidate doc checks in pre-commit via run_doc_checks_fast; move doc metrics to manual stage.
- Use lockfile installs for Python 3.12 CI jobs and set Mermaid/CLI smoke concurrency hints.
- Align documentation-quality workflow with lockfile installs.

---

## Impacted Modules

- scripts/checks/check_cli_smoke.py
- .pre-commit-config.yaml
- .config/ci/github-actions.yml.template
- .config/ci/gitlab-ci.yml.template
- .config/ci/README.md
- .github/workflows/documentation-quality.yml

---

## Spec Delta

- None (workflow/config acceleration only).

---

## Risks

- Low: pre-commit doc checks now run through a consolidated fast hook.

---

## Validation

- Not run (config/workflow changes only).

---

## Migration Notes

- Use `pre-commit run --all-files --hook-stage manual` to include doc metrics locally.
- CI 3.12 jobs now install from requirements-dev.lock for faster, pinned dependency resolution.
