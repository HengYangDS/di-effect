# Proposal: Accelerate Hosted CI Routing

---

## Why

As of 2026-05-22, hosted CI spends runner time on heavyweight lanes even when the diff cannot affect
those lanes, and several hosted lanes wait for policy completion despite not consuming policy
artifacts. That creates slow feedback for documentation, skill, and CI-template edits without
increasing proof strength.

---

## What Changes

In scope:

- Make hosted GitLab heavyweight lanes path-aware before job startup.
- Let relevant hosted GitLab lanes start without policy-stage serialization.
- Keep `policy`, `precommit`, and `gitleaks` as the always-on hosted safety floor.
- Keep schedules, manual/API/triggered runs, and tags conservative by running heavyweight lanes.
- Remove unnecessary GitHub Actions `needs: policy` edges and cancel obsolete same-ref workflow
  runs.
- Use the tracked dev lock for hosted matrix bootstrap where a lock already exists.

Out of scope:

- Weakening policy, precommit, or secrets scanning gates.
- Replacing hosted CI with local emulation.
- Introducing a new CI provider or deploy lane.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-runtime-acceleration; reuse=extend; change=hosted CI
  proof lanes MAY avoid unrelated heavyweight job startup and unnecessary policy-stage serialization
  while preserving fail-closed full proof for schedules, manual/API/triggered runs, and tags;
  facet:surface=cli,schema; facet:lifecycle=runtime,validation; facet:execution=host,container;
  facet:consumer=agent,human

---

## Impact

- Affected code/tests:

  - [`.config/ci/gitlab-ci.yml.template`][ref-1]
  - [`.gitlab-ci.yml`][ref-2]
  - [`.config/ci/github-actions.yml.template`][ref-3]
  - [`.github/workflows/ci.yml`][ref-4]
  - [`tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`][ref-5]
  - [`.config/ci/README.md`][ref-6]

- Interfaces, migrations, or operational risks:

  - GitLab hosted push and merge-request pipelines become path-aware for heavyweight lanes.
  - Scheduled, manual/API/triggered, and tag pipelines keep conservative full-lane behavior.
  - The always-on safety floor remains unchanged.

[ref-1]: ../../../.config/ci/gitlab-ci.yml.template
[ref-2]: ../../../.gitlab-ci.yml
[ref-3]: ../../../.config/ci/github-actions.yml.template
[ref-4]: ../../../.github/workflows/ci.yml
[ref-5]: ../../../tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py
[ref-6]: ../../../.config/ci/README.md
