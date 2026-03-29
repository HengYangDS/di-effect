---
id: CHG-20260223-ci-precommit-acceleration
status: accepted
owner: unassigned
date: 2026-02-23
summary: Parallelize CLI smoke checks and add optional timeout/version flags.
links:
  spec:
  decision:
ssot_refs: []
---

# CI + Pre-commit Acceleration

---

## Summary

- Parallelize CLI smoke checks and add optional timeout/version flags.
- Consolidate doc checks in pre-commit via run_doc_checks_fast and move doc metrics to manual stage.
- Add pydantic1/2 CI test jobs and auto pydantic adapters to validate cross-version behavior.
- Drop interrogate from pre-commit (docstring coverage is handled by docstr-coverage).
- Use lockfile installs for Python 3.12 CI jobs and set Mermaid/CLI smoke concurrency hints.
- Align documentation-quality workflow with lockfile installs (later removed; doc checks now run via
  RUN-01/RUN-74A).

- Align pydoclint return-section rules with Google style to avoid DOC202 conflicts.
- Rewrite .config documentation for clearer layout, rules, and workflows.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py](../../../../packages/di-effect-stdlib/src/di_effect_stdlib/config/loaders/core.py)
- [packages/di-effect-validators/src/di_effect_validators/adapters.py](../../../../packages/di-effect-validators/src/di_effect_validators/adapters.py)
- [tests/unit/di_effect_stdlib/test_system_config.py](../../../../tests/unit/di_effect_stdlib/test_system_config.py)
- [tests/unit/di_effect_validators/test_validators_adapters.py](../../../../tests/unit/di_effect_validators/test_validators_adapters.py)
- [scripts/checks/check_cli_smoke.py](../../../../scripts/checks/check_cli_smoke.py)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [.config/README.md](../../../../.config/README.md)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- [.config/env/README.md](../../../../.config/env/README.md)
- [.config/lint/README.md](../../../../.config/lint/README.md)
- [.config/lint/prose/README.md](../../../../.config/lint/prose/README.md)
- [.config/lint/markdown/README.md](../../../../.config/lint/markdown/README.md)
- [.config/requirements/README.md](../../../../.config/requirements/README.md)
- [.config/tooling/README.md](../../../../.config/tooling/README.md)
- .github/workflows/documentation-quality.yml (removed in 2026-02-23 agent guide reorg)
- [pyproject.toml](../../../../pyproject.toml)
- rules/lint/baselines/pydoclint-baseline.json

---

## Spec Delta

- None (workflow/config acceleration only).

---

## Risks

- Low: pre-commit doc checks now run through a consolidated fast hook.
- Low: CI adds two extra test jobs for pydantic compatibility.

---

## Validation

- python -m pre_commit run --all-files
- python -m scripts.run.run_policy
- python -m scripts.run.run_tests

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use `pre-commit run --all-files --hook-stage manual` to include doc metrics locally.
- Docstring coverage is via `python -m scripts.run.run_docstr_coverage` (interrogate removed).
- CI 3.12 jobs now install from requirements-dev.lock for faster, pinned dependency resolution.
- CI now includes pydantic1/2 test jobs; keep optional lockfiles in sync with RUN-73.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
