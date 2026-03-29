---
id: CHG-20260305-ci-emulator-docker-gate-and-section-header-checks
status: accepted
owner: unassigned
date: 2026-03-05
summary: Enforced Docker-gate-only execution for local CI emulator orchestration.
links:
  spec:
  decision:
ssot_refs: []
---

# CI Emulator Docker-Gate Enforcement and Root Section Header Checks

---

## Summary

- Enforced Docker-gate-only execution for local CI emulator orchestration.
- Added a dedicated root section-header checker for root configuration files.
- Replaced `just --fmt` usage in lint/format lanes with the new root section-header check/fix flow.
- Updated CI docs with Docker-gate command examples and break-glass guidance.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/run/run_ci_emulators.py](../../../../scripts/run/run_ci_emulators.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/checks/check_section_headers.py](../../../../scripts/checks/check_section_headers.py)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [justfile](../../../../justfile)
- [.config/ci/README.md](../../../../.config/ci/README.md)
- [tests/unit/scripts/test_run_ci_emulators.py](../../../../tests/unit/scripts/test_run_ci_emulators.py)
- [tests/unit/scripts/test_check_section_headers.py](../../../../tests/unit/scripts/test_check_section_headers.py)

---

## Spec Delta

- Local CI emulator entrypoints now fail fast on host unless:

  - running in Docker gate (`DI_EFFECT_IN_DOCKER_GATE=1`), or
  - running in hosted CI (`CI/GITHUB_ACTIONS/GITLAB_CI=true`), or
  - explicit break-glass (`DI_EFFECT_ALLOW_HOST_GATES=1`).

- Root config style conformance is now governed by `scripts.checks.check_section_headers`
  and wired into pre-commit, lint, format, and policy gates.

---

## Risks

- Low: new gate may block developers with misconfigured Docker runtime until they use Docker gate
  or break-glass mode.

- Low: root section-header normalizer can touch formatting in root config files; covered by tests.

---

## Validation

- `python -m ruff check scripts/checks/check_section_headers.py scripts/run/run_ci_emulators.py`
- `python -m pytest tests/unit/scripts/test_run_ci_emulators.py`
  `tests/unit/scripts/test_check_section_headers.py -q --no-cov`

- `python -m scripts.checks.check_section_headers --check justfile .pre-commit-config.yaml .config/ci/README.md`
- `python -m scripts.run.run_compliance_report`
- `python -m scripts.maintenance.update_doc_auto_blocks`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Use Docker gate for emulator runs:
  `docker compose -f tools/autonomy/docker-compose.autonomy-dev.yml up -d dev-gate`
  then `docker compose ... exec -T dev-gate python -m scripts.run.run_ci_emulators ...`.

- Keep `DI_EFFECT_ALLOW_HOST_GATES=1` only for emergency break-glass usage.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
