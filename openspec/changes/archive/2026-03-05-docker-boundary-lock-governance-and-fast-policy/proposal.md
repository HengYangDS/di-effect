---
id: CHG-20260305-docker-boundary-lock-governance-and-fast-policy
status: accepted
owner: unassigned
date: 2026-03-05
summary: Added a new execution-boundary gate (`check_execution_boundary`) and wired it into lint and pre-commit.
links:
  spec:
  decision:
ssot_refs: []
---

# Docker Boundary Lock Governance and Fast-Policy Pre-Push Optimization

---

## Summary

- Added a new execution-boundary gate (`check_execution_boundary`) and wired it into lint and pre-commit.
- Extended hook concurrency governance with shared git-ops lock semantics and poller awareness.
- Added manual human-window lock enforcement for unattended commit/poll flows.
- Optimized fast CI policy invocation to use changed-only scope for lower strict pre-push latency.
- Added governance artifacts (`CODEOWNERS`, GitHub PR template, GitLab MR template).
- Restored missing section-governance lint config required by policy/config-layout gates.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.githooks/pre-commit](../../../../.githooks/pre-commit)
- [.githooks/pre-push](../../../../.githooks/pre-push)
- [.pre-commit-config.yaml](../../../../.pre-commit-config.yaml)
- [justfile](../../../../justfile)
- [.config/tooling/repo/section_governance.toml](../../../../.config/tooling/repo/section_governance.toml)
- [scripts/checks/check_execution_boundary.py](../../../../scripts/checks/check_execution_boundary.py)
- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- `scripts/maintenance/run_autonomous_if_dirty.py`
- [scripts/run/run_ci_pipeline.py](../../../../scripts/run/run_ci_pipeline.py)
- [.github/CODEOWNERS](../../../../.github/CODEOWNERS)
- [.github/pull_request_template.md](../../../../.github/pull_request_template.md)
- [.gitlab/merge_request_templates/Default.md](../../../../.gitlab/merge_request_templates/Default.md)
- `docs/ssot/guides/reference/autonomous-execution.md`

---

## Spec Delta

- Local quality and CI lanes are now explicitly enforced by `check_execution_boundary` markers and
  Docker-route validation.

- Unattended commit automation respects manual human lock file
  `var/tools/autonomous/locks/manual-window.lock` and will not auto-commit while active.

- Fast CI policy gate now runs in changed-only scope (`run_policy --changed-only`) to reduce
  strict pre-push runtime for small diffs.

- Governance review checklist now requires explicit execution-boundary and concurrency assertions
  in both GitHub and GitLab review templates.

---

## Risks

- Low: changed-only policy scope in fast CI may miss some full-scan findings until full CI lanes.
- Low: manual lock can pause unattended commits if left behind accidentally.
- Low: CODEOWNERS usernames/teams must map to real org handles in hosted platform settings.

---

## Validation

- `python -m scripts.checks.check_execution_boundary`
- `python -m pytest tests/unit/scripts/test_check_execution_boundary.py -q`
- `python -m pytest tests/unit/scripts/test_run_autonomous_if_dirty.py -q`
- `python -m pytest tests/unit/scripts/test_autonomous_evolve.py -q`
- `python -m pytest tests/unit/scripts/test_run_ci_pipeline.py -q`
- `python .githooks/pre-push` (smoke)
- `DI_EFFECT_PRE_PUSH_STRICT=1 python .githooks/pre-push` (strict)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Human manual window lock procedure:
  create/remove `var/tools/autonomous/locks/manual-window.lock` around host-side manual git
  operations when unattended commits must be blocked temporarily.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
