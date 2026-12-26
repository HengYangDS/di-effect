# Tasks

## 1. Pin and shared rule

- [ ] 1.1 Move `"github:HengYangDS/ethos"` in `.config/mise/config.toml` from 0.2.0 to
      0.3.0-beta.1 and `uv` from 0.13.15 to 0.14.0, then regenerate `.config/mise/mise.lock` with
      native `mise lock`; done when the lock holds 0.3.0-beta.1 and 0.14.0 for the declared
      platforms and `mise lock --check --json` reports no problem.
- [ ] 1.2 Apply `ethos lane repair-paradigm --apply` so `openspec/config.yaml` carries the new
      shared design rule on derived measures and protected outcomes; done when the paradigm
      report has no required gap and `openspec/config.yaml` carries the rule in its design rules.
- [ ] 1.3 Rebind the repository runtime to 0.3.0-beta.1 with `ethos hook install` and record the
      rollback digest; done when `ethos status --json` reports 0.3.0-beta.1 with no required gap.
- [ ] 1.4 Record the move under `Unreleased` in `CHANGELOG.md`; done when
      `ethos lane format --check --json` passes.

## 2. Verification

- [ ] 2.1 Check the repository on 0.3.0-beta.1; done when `mise run check` passes and
      `ethos prove --readiness --execute` passes.
