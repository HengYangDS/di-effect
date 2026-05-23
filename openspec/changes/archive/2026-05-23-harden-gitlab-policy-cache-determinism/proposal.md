# Proposal: Harden GitLab Policy Cache Determinism

---

## Why

Hosted GitLab policy jobs restored and saved policy cache archives without warning, but repeated
warm runs still reported `cache=0/N`. Investigation showed the repository cache declarations and
fingerprints were stable, while the local Docker Runner exposed fragmented `/cache` storage across
runner slots.

The repository should still own the invariant it can enforce: only the policy job writes the hosted
policy cache, and those writes must be serialized across concurrent pipelines. Runner cache storage
determinism remains an operational prerequisite, documented in the CI parity guidance rather than
duplicated as repository truth.

## What Changes

In scope:

- Serialize hosted GitLab `policy` jobs with a `policy-cache` resource group.
- Extend tests so the GitLab template and generated projection prove the serialized cache writer.
- Record the runner-cache determinism diagnostic in CI and skill guidance.

Out of scope:

- Adding a repository-owned replacement cache service.
- Caching heavyweight runtime directories.
- Changing cache key inputs or weakening policy fingerprints.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-gitlab-policy-cache-determinism; reuse=extend;
  change=hosted GitLab policy cache writeback is serialized across concurrent pipelines;
  facet:surface=ci; facet:lifecycle=validation

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `.config/ci/README.md`
  - `skills/di-effect-ci-runtime-parity-diagnosis/references/ci_runtime_parity_reference.md`

- Interfaces, migrations, or operational risks:

  - Hosted GitLab policy jobs no longer write the same cache key concurrently.
  - Effective cache hits still require a deterministic GitLab Runner cache backend or shared
    `/cache` mount.
