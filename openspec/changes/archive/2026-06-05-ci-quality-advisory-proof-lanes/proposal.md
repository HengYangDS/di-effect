# Proposal: ci-quality-advisory-proof-lanes

---

## Why

The dependency and tooling refresh made hosted CI more sensitive to git-history availability,
long-running quality lanes, and advisory coverage consumers. The generated GitHub and GitLab
surfaces need explicit time budgets, full checkout history for diff-aware gates, and a downstream
advisory quality step that consumes coverage JSON without turning the general test lane into the
repository-wide coverage fail-under gate.

---

## What Changes

In scope:

- Add bounded timeouts to hosted GitHub jobs and the hosted GitLab default.
- Fetch full git history in GitHub checkout so diff-aware proof lanes can resolve refs.
- Make hosted test lanes emit coverage JSON and run the advisory quality check from that artifact.
- Route `tox` lint through repo-owned quality command wrappers instead of direct tool entrypoints.
- Tighten the mypy ignore baseline so repo-owned quality wrappers do not preserve retired broad
  ignore patterns.

Out of scope:

- Changing the blocking coverage fail-under policy.
- Replacing the full policy lane or pre-push publication gate.
- Adding new CI providers.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-ci-quality-advisory-lanes; reuse=extend; change=hosted CI
  test lanes emit coverage JSON for advisory quality checks, hosted jobs declare explicit timeouts,
  GitHub checkout keeps full diff history, tox lint delegates to repo-owned quality wrappers, and
  stale broad mypy ignore patterns are removed; facet:surface=ci,tox; facet:consumer=maintainer

---

## Impact

- Affected code/config:

  - Path:

    ```text
    .config/ci/templates/hosted/github-actions.yml
    .config/ci/templates/hosted/gitlab-ci.yml
    .github/workflows/ci.yml
    .gitlab-ci.yml
    pyproject.toml
    tox.ini
    tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py
    ```

- Validation:

  - `di-effect repo openspec official validate ci-quality-advisory-proof-lanes --strict`
  - `di-effect repo check config ci-template-consistency`
  - `di-effect repo check quality advisory --help`
  - `di-effect repo check quality ruff check --help`
