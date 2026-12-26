# Tasks

## 1. Pin and shared rule

- [x] 1.1 Move
      (2026-12-26: `mise lock` wrote ETHOS 0.3.0-beta.1 and uv 0.14.0 into `mise.lock` (lockfile_version 4); `mise lock --check --json` reports 12 targets with no problem.) `"github:HengYangDS/ethos"` in `.config/mise/config.toml` from 0.2.0 to
      0.3.0-beta.1 and `uv` from 0.13.15 to 0.14.0, then regenerate `.config/mise/mise.lock` with
      native `mise lock`; done when the lock holds 0.3.0-beta.1 and 0.14.0 for the declared
      platforms and `mise lock --check --json` reports no problem.
- [x] 1.2 Apply
      (2026-12-26: the shared design rule arrived on the candidate with commit 940041488; after refresh-base onto b5bb8ee66 this lane inherits it in `openspec/config.yaml` and edits no rule, and `ethos prove --readiness --execute` reports `pass observed`.) `ethos lane repair-paradigm --apply` so `openspec/config.yaml` carries the new
      shared design rule on derived measures and protected outcomes; done when the paradigm
      report has no required gap and `openspec/config.yaml` carries the rule in its design rules.
- [x] 1.3 Rebind
      (2026-12-26: `ethos hook install --root <lane> --runtime <0.3.0-beta.1 runtime> --reason …` installed the hooks; runtime pointer names 0.3.0-beta.1, rollback digest 2e61104bf81e7deb… (0.2.0); `ethos status --json` reports `pass ready`.) the repository runtime to 0.3.0-beta.1 with `ethos hook install` and record the
      rollback digest; done when `ethos status --json` reports 0.3.0-beta.1 with no required gap.
- [x] 1.4 Record
      (2026-12-26: the `[Unreleased]` `Changed` block in `CHANGELOG.md` carries the move; `ethos lane format --check --json` passes.) the move under `Unreleased` in `CHANGELOG.md`; done when
      `ethos lane format --check --json` passes.

## 2. Verification

- [x] 2.1 Check
      (2026-12-27 on commit 47c8bc2de, which records the behavior interpreter under 0.3.0-beta.1 in `tests/unit/repository/test_interpreter_matrix.py`: `mise run check` passed under host-admission ticket 01798302762801233000-25242, admitted 00:34:32, released 00:36:31, exit 0, 4337 passed, 76 skipped; `ethos prove --readiness --execute` reports `pass observed`.) the repository on 0.3.0-beta.1; done when `mise run check` passes and
      `ethos prove --readiness --execute` passes.
