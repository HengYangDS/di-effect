---
id: CHG-20260309-p0-p7-strict-lane-readiness-hardening
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Harden strict P0-P7 rollout by fixing DocOS registry drift, reducing legacy-marker false positives, and adding env-file preloading for provider readiness gates.
links:
  spec: specs/0008-provider-boundary-and-control-plane-lock.md
  decision: decisions/0007-provider-boundary-and-single-master-enforcement.md
ssot_refs:
  - docs/ssot/planning/02/06_UNATTENDED_EXECUTION_FULL_ROADMAP.md
  - docs/ssot/planning/02/10_P0_P7_AUTONOMOUS_ORCHESTRATION_PROTOCOL.md
---

# P0-P7 Strict Lane Readiness Hardening

---

## Summary

Close strict-lane operational gaps discovered during unattended rollout execution:

- sync DocOS registry state to remove P4 batch drift failures;
- run strict P6 legacy marker checks in full scope without scanning tests fixtures;
- preload rollout commands from a canonical env file path to support provider readiness gates.

---

## Why

- Strict lane cannot be considered production-ready if it fails on known false positives.
- GitLab-first provider gates need deterministic env loading in unattended runs.
- DocOS check mode must run against current registry state in strict orchestration.

---

## Impacted Modules

- `scripts/maintenance/run_p0_p7_rollout.py`
- `scripts/checks/check_no_shims_or_deprecated.py`
- `.config/env/tools/.env.tools.example`
- `.config/env/tools/README.md`
- `docs/ssot/_meta/registry.toml`
- `tests/unit/scripts/test_run_p0_p7_rollout.py`

---

## Spec Delta

- Add `--env-file`/`--no-env-file` support to the P0-P7 rollout runner.
- Preload rollout subprocess environment from `.config/env/tools/.env.tools.local`.
- Keep strict P6 semantics as full-scope while excluding tests fixture noise.
- Refresh DocOS registry snapshot to satisfy strict batch checks.
- Publish GitLab provider env requirements in tooling env templates/docs.

---

## Risks

- Provider readiness still requires real GitLab credentials; placeholders are insufficient for
  real API operations.
- Registry refresh can create merge pressure when concurrent doc migrations are active.

---

## Validation

- `pytest --no-cov -q tests/unit/scripts/test_run_p0_p7_rollout.py`
- `pytest --no-cov -q tests/unit/scripts/test_check_no_shims_or_deprecated.py`
- `python -m scripts.checks.check_no_shims_or_deprecated --full-scope --exclude-tests`
- `python -m scripts.run.run_docos_rollout --mode check --from batch-00 --to batch-06 --continue-on-error`
- `python -m scripts.maintenance.run_p0_p7_rollout --keep-going`

---

## Rollback

- Revert this change note and associated code/doc updates as one change set.
- Restore previous P6 command options and rollout env behavior.

---

## Migration Notes

- For strict unattended runs, populate:
  `DI_EFFECT_GITLAB_URL`, `DI_EFFECT_GITLAB_TOKEN`, `DI_EFFECT_GITLAB_PROJECT_ID`
  in `.config/env/tools/.env.tools.local` (or pass `--env-file`).

---

## Evidence

- `var/artifacts/autonomy/p0_p7_rollout_report.json`
- `var/reports/docos/batch-*.json`
