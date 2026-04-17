# CI Execution Checklist

- **Status**: Active
- **Last Updated**: 2026-04-17
- **Reference map**: [CI Contract](ci-contract.md)

## Scope

This checklist is the day-to-day execution companion for [CI Contract](ci-contract.md).

Use this document when you need concrete commands and pass criteria.

Primary commands below use `just` aliases. They resolve Docker gate compose/project defaults from
[`justfile`](../../justfile) and
[`packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py`](../../packages/di-effect-tooling/src/di_effect_tooling/repo/tool_stack/defaults.py).
Hosted template generation and drift checks use
[`scripts/sync/sync_ci_templates.py`](../../scripts/sync/sync_ci_templates.py); the underlying
local gate entrypoint is
[`scripts/run/run_ci_pipeline.py`](../../scripts/run/run_ci_pipeline.py). Use
`just docker-gate-exec ...` only when you need custom gate arguments that do not already have a
named recipe.

---

## Mode A: Docker-Gate Baseline (Default)

Use when hosted CI files are not tracked and Docker gate is the source of truth.

### Steps

1. Sync environment dependencies.
1. Ensure Docker gate is running:
   `just docker-gate-up gate-ci`
1. Optional image observability before CI:
   `just docker-gate-images`
1. Run full CI gate in Docker:
   `just ci`
1. Optional fast iteration loop (changed-only tests, no fallback full-test sweep):
   `just ci-fast`
1. Optional custom gate route when a named recipe is not enough:
   `just docker-gate-exec gate-ci args="python -m scripts.run.run_ci_pipeline --mode full"`
1. Review outputs under `var/reports/`.

### Pass Criteria

- Pre-commit stage passes.
- Policy stage passes.
- Test stage passes.
- No non-canonical artifact drift is introduced.

---

## Mode B: Hosted CI Enabled (GitHub or GitLab)

Use when one hosted platform is active and generated CI files are part of review flow.

### Steps

1. Generate hosted file from template:

   - GitHub: `python -m scripts.sync.sync_ci_templates --target github --force`
   - GitLab: `python -m scripts.sync.sync_ci_templates --target gitlab --force`

1. Verify template sync:
   `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`
1. Run strict Docker gate:
   `just ci-strict`
1. Open PR/MR with template source changes and generated file changes together.

### Pass Criteria

- Template check passes with `--require-present`.
- Strict Docker gate passes.
- Hosted pipeline passes on target platform.

---

## Mode C: Dual-Platform (GitHub + GitLab)

Use when both platforms run in parallel.

### Steps

1. Generate both hosted files:
   `python -m scripts.sync.sync_ci_templates --target github,gitlab --force`
1. Run strict template check:
   `python -m scripts.sync.sync_ci_templates --target github,gitlab --check --require-present`
1. Run strict Docker gate:
   `just ci-strict`
1. Compare platform run outputs (status, failed stage, artifact shape, runtime).
1. Resolve any parity drift before merging.

### Pass Criteria

- Same gate intent passes on both hosted platforms.
- Artifact paths and report semantics remain equivalent.
- No platform-specific bypasses are introduced.

---

## Rollback Checklist

Use when a CI template change causes unexpected failures.

1. Revert template change in `.config/ci/*.template` (see
   [`.config/ci/README.md`](../../.config/ci/README.md)).
1. Re-generate hosted file(s) from reverted template.
1. Re-run strict template check.
1. Re-run strict Docker gate.
1. Re-open platform run and confirm recovery.

---

## Hosted GitLab Failure Triage

When a hosted GitLab pipeline fails after a local green run, or when `dev` and `master` disagree,
use [GitLab CI Failure Triage](gitlab-ci-failure-triage.md)
before editing code.

Required first step:

1. Confirm the latest `dev` and `master` pipelines are running on the same SHA.

Only after the SHA check should you decide whether the failure is:

1. a repository correctness issue,
1. an OpenSpec lifecycle/formatting issue, or
1. a hosted infrastructure flake that should be retried.

---

## Weekly Ops Checklist

Use this once per week while hosted CI is active.

1. Run template drift check with `--require-present`.
1. Review flaky failures in pre-commit/policy/tests.
1. Compare GitHub/GitLab stage durations (if dual-platform enabled).
1. Verify reports still land under `var/reports/`.
1. Check image hygiene (`just docker-gate-images`) and prune if needed (`just docker-gate-prune`).
1. Track action items in your release/dev board.
