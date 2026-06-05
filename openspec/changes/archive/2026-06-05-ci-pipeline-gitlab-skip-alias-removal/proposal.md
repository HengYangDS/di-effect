# Proposal: ci-pipeline-gitlab-skip-alias-removal

---

## Why

The CI pipeline now owns a provider-neutral hosted-CI lint stage, but its CLI still accepted the old
GitLab-specific skip flag as an alias for `--skip-hosted-ci-lint`.

Keeping the alias makes a retired provider-specific command surface active even though the stage is
now shared across hosted CI providers. Operators should use the canonical hosted-CI skip flag, and
the old GitLab-specific spelling should fail at parsing.

---

## What Changes

In scope:

- Remove the retired GitLab-specific skip alias from `di_effect_tooling.repo.ci.pipeline.control`.
- Keep the canonical `--skip-hosted-ci-lint` option unchanged.
- Update tests so help output excludes the retired alias and parsing rejects it.
- Extend residue-boundary to reject the retired flag and snake_case marker in active source.

Out of scope:

- Changing hosted-CI stage planning or provider validation behavior.
- Removing the canonical hosted-CI skip option.
- Rewriting archived OpenSpec history that records the earlier compatibility behavior.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=local-ci-hosted-ci-skip; reuse=extend; change=CI pipeline rejects
  the retired GitLab-specific skip alias and keeps the canonical hosted-CI skip option;
  facet:surface=cli; facet:lifecycle=validation
- `proof-baseline`: subject=active-residue-boundary; reuse=extend; change=residue-boundary rejects
  active CI GitLab skip alias markers; facet:surface=quality; facet:consumer=agent

---

## Impact

- Affected code:

  - `di_effect_tooling.repo.ci.pipeline.control`
  - residue-boundary governance proof
  - focused CI pipeline and residue-boundary tests

- Validation:

  - focused CI pipeline tests
  - residue-boundary and retired-term governance proofs
  - OpenSpec validation and archive layout checks
