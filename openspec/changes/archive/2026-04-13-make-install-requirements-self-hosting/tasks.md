# Tasks: Make Install Requirements Self-Hosting

---

## Status

- State: archived
- Progress: 14/14 completed
- Last Updated: 2026-04-13

---

## Completed Work

---

## Change Preparation

- [x] 0.1 Confirm the failure belongs to `kernel` bootstrap ownership.
- [x] 0.2 Confirm the canonical requirements-management logic can stay package-owned.
- [x] 0.3 Record the compatibility posture for historical entrypoint flags.

---

## Implementation

- [x] 1.1 Rewrite the bootstrap-safe requirements shell behind `di-effect env install` to
  stdlib-only argument parsing.
- [x] 1.2 Preserve delegation to `di_effect_tooling.repo.requirements_management`.
- [x] 1.3 Keep the documented operational flags intact and accept compatibility-only historical
  flags.
- [x] 1.4 Add regression tests and release notes for the self-hosting requirements entrypoint.
- [x] 1.5 Retire compatibility-only script helper aliases once tracked callers no longer need them.
- [x] 1.6 Move requirements path and install-command coverage to package-owner tests.

---

## Validation

- [x] 2.1 Run `openspec validate --changes`.
- [x] 2.2 Run targeted install-requirements tests.
- [x] 2.3 Prove the bootstrap-safe shell behind `di-effect env install --group dev --print-path`
  works from a bare interpreter.
- [x] 2.4 Validate package-owner coverage for requirements-management helpers after wrapper
  retirement.
- [x] 2.5 Archive the change after closeout and live-spec synchronization.
