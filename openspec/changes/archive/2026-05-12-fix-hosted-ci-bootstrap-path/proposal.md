# Proposal: Fix Hosted CI Bootstrap Path

---

## Why

Hosted GitLab `policy` jobs can pass every policy gate and still fail when a subsequent script block
re-enters the `di-effect` command plane through a PATH-resolved command path under `var/tmp`.
`var/tmp` is disposable runtime state, and hosted shells can keep resolved command paths across the
job lifetime. That combination makes a temp-root command bootstrap too fragile for hosted proof
lanes.

Local emulators also need to expose this class of drift before remote publication. The bootstrap
path must therefore live under a registered stable runtime subject and be asserted by tracked tests.

---

## What Changes

In scope:

- Move GitLab hosted and local CI command-plane shims and downloaded helper binaries from
  `var/tmp/ci/bin` to the registered `var/tools/ci/bin` runtime subject.
- Register `var/tools/ci` in the artifact policy so layout governance treats CI helper binaries as
  live job runtime state instead of residue.
- Add regression tests that reject GitLab CI bootstrap regressions back to `var/tmp/ci/bin`.
- Document the hosted CI drift lesson in the CI README and the CI emulator drift skill reference.

Out of scope:

- Changing GitHub Actions helper-binary layout.
- Reworking policy cleanup semantics for disposable `var/tmp` state.
- Publishing task or integration branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=GitLab CI proof lanes MUST keep command-plane bootstrap and helper
  binaries under registered stable runtime state so subsequent script blocks can re-enter after temp
  cleanup; subject=hosted-gitlab-ci-bootstrap-path; reuse=extend;
  facet:lifecycle=validation,runtime; facet:surface=cli; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected CI/template surfaces:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/gitlab-ci.local.yml`
  - `.config/ci/gitlab-ci.local.matrix.yml`

- Affected governance and proof surfaces:

  - `.config/tooling/repo/artifacts.toml`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `tests/unit/di_effect_tooling/test_artifacts_policy.py`
  - `.config/ci/README.md`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`

- Operational risk:

  - CI helper binaries now live in a registered job-runtime subject. The subject is still ignored
    runtime state and remains local to each CI checkout.
