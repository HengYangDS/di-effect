# Proposal: Collapse CI Policy Duplicate Governance Gates

---

## Why

Hosted policy jobs already invoke the repository-owned `fast-cached` and `full-cached` policy
profiles. Those profiles select Python layout, public/private boundary, execution-surface, public
API, and exception-budget checks with the scope rules owned by the policy runtime.

The hosted CI templates still run a second shell block of the same governance checks after the
policy profile completes. That duplicates work, adds about a minute to observed GitLab policy jobs,
and creates a split-authority risk because the ad hoc shell block can drift from the profile's
selected scope.

---

## What Changes

In scope:

- Treat the cached policy profile as the only hosted CI authority for Python/public-private
  governance gates.
- Remove the GitHub Actions `Python public/private governance gates` step.
- Remove the matching GitLab post-policy shell block.
- Keep the policy profile invocations, cache initialization, cache finalization, and artifacts
  unchanged.
- Add focused CI template tests that fail if duplicate shell gates return.

Out of scope:

- Changing policy profile membership.
- Changing changed-scope versus full-scope semantics.
- Changing local hook behavior or local CI pipeline generation.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-policy-profile-authority; reuse=reuse; change=hosted policy
  jobs route Python/public-private governance through the selected cached policy profile and do not
  run a second CI-local shell gate after profile completion; facet:lifecycle=validation;
  facet:execution=container

---

## Impact

- Affected code/tests:

  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.yml.template`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `openspec/specs/proof-lane-execution/spec.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`

- Interfaces, migrations, or operational risks:

  - Hosted policy coverage depends on the cached policy profiles, which already list the removed
    governance gates.
  - The change intentionally removes redundant elapsed time without weakening policy profile
    selection.
