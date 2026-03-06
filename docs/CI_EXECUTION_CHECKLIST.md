# CI Execution Checklist

- **Status**: Active
- **Last Updated**: 2026-03-06
- **Reference map**: [CI Contract](CI_CONTRACT.md)

---

## Scope

This checklist is the day-to-day execution companion for `CI_CONTRACT.md`.

Use this document when you need concrete commands and pass criteria.

---

## Mode A: Docker-Gate Baseline (Default)

Use when hosted CI files are not tracked and Docker gate is the source of truth.

### Steps

1. Sync environment dependencies.
1. Ensure Docker gate is running:
   `docker compose --project-name di-effect-autonomy`
   `-f tools/autonomy/docker-compose.autonomy-dev.yml up -d gate-ci`
1. Optional image observability before CI:
   `just docker-gate-images`
1. Run full CI gate in Docker:
   `docker compose --project-name di-effect-autonomy`
   `-f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci`
   `python -m scripts.run.run_ci_pipeline --mode full`
1. Optional fast iteration loop (changed-only tests, no fallback full-test sweep):
   `docker compose --project-name di-effect-autonomy`
   `-f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci`
   `python -m scripts.run.run_ci_pipeline --mode fast`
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
   `docker compose --project-name di-effect-autonomy`
   `-f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci`
   `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates`
   `--hosted-templates-require-present`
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
   `docker compose --project-name di-effect-autonomy`
   `-f tools/autonomy/docker-compose.autonomy-dev.yml exec -T gate-ci`
   `python -m scripts.run.run_ci_pipeline --mode full --check-hosted-templates`
   `--hosted-templates-require-present`
1. Compare platform run outputs (status, failed stage, artifact shape, runtime).
1. Resolve any parity drift before merging.

### Pass Criteria

- Same gate intent passes on both hosted platforms.
- Artifact paths and report semantics remain equivalent.
- No platform-specific bypasses are introduced.

---

## Rollback Checklist

Use when a CI template change causes unexpected failures.

1. Revert template change in `.config/ci/*.template`.
1. Re-generate hosted file(s) from reverted template.
1. Re-run strict template check.
1. Re-run strict Docker gate.
1. Re-open platform run and confirm recovery.

---

## Weekly Ops Checklist

Use this once per week while hosted CI is active.

1. Run template drift check with `--require-present`.
1. Review flaky failures in pre-commit/policy/tests.
1. Compare GitHub/GitLab stage durations (if dual-platform enabled).
1. Verify reports still land under `var/reports/`.
1. Check image hygiene (`just docker-gate-images`) and prune if needed (`just docker-gate-prune`).
1. Track action items in your release/dev board.
