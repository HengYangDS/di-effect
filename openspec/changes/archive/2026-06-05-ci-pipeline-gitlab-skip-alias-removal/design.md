# Design: ci-pipeline-gitlab-skip-alias-removal

---

## Decision

The CI pipeline exposes one hosted-CI skip option: `--skip-hosted-ci-lint`. The previous
GitLab-specific spelling is no longer a parser alias because the stage is provider-neutral.

Residue-boundary now treats the retired spelling and matching snake_case marker as active-source
residue.

---

## Rejected Alternatives

- Keep the old flag as an alias for older invocations.

  Rejected because the hosted-CI stage is no longer GitLab-specific and the old flag preserves a
  provider-specific compatibility path as active behavior.

- Remove skip support entirely.

  Rejected because the canonical hosted-CI skip option is still a real local pipeline control.
