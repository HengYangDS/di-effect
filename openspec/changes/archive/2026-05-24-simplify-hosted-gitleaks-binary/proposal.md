# Proposal: Simplify Hosted Gitleaks Binary Lane

---

## Why

The prior thin-bootstrap change proved that ordinary hosted gitleaks scans no longer need the full
Python development dependency lock. A remaining inconsistency is the scheduled full-repository path:
it still invokes `pre-commit run gitleaks`, while the hosted job only installs `pre-commit` and does
not provide the Go runtime needed by the upstream `language: golang` gitleaks hook.

Hosted CI already downloads the gitleaks binary for every gitleaks job. The simpler contract is one
hosted binary lane:

- scheduled pipelines run a full-repository gitleaks binary scan;
- ordinary push and merge-request pipelines run a commit-range gitleaks binary scan;
- local pre-commit coverage remains local to the repo gitleaks command and hook contract.

---

## What Changes

In scope:

- Remove hosted gitleaks dependence on pre-commit and Python setup.
- Run scheduled hosted gitleaks as a full-repository binary scan using `.gitleaks.toml`.
- Keep ordinary hosted gitleaks as a commit-range binary scan using `.gitleaks.toml`.
- Use `alpine:3.20` for the GitLab gitleaks job so the thin lane installs only `git` and `curl`.
- Update proof specs, CI template consistency policy, and focused tests to match the binary lane.

Out of scope:

- Changing the gitleaks version.
- Changing local pre-commit hook semantics.
- Introducing a custom CI image or registry publishing flow.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=hosted-secret-scan-proof; reuse=reuse; change=scheduled and ordinary
  hosted gitleaks both use the same binary lane, with scheduled pipelines scanning the full
  repository history and ordinary pipelines scanning the changed commit range;
  facet:lifecycle=validation; facet:execution=container
- `proof-lane-execution`: subject=hosted-gitleaks-execution; reuse=reuse; change=hosted gitleaks no
  longer depends on pre-commit hook execution and instead shares `.gitleaks.toml` through direct
  binary invocation; facet:lifecycle=validation; facet:execution=container

---

## Impact

- Affected code/tests:

  - `.config/ci/github-actions.yml.template`
  - `.config/ci/gitlab-ci.yml.template`
  - `.github/workflows/ci.yml`
  - `.gitlab-ci.yml`
  - `.config/tooling/repo/ci_template_consistency.toml`
  - `openspec/specs/proof-baseline/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - `tests/unit/di_effect_tooling/lint/cli/test_gitleaks_local.py`

- Interfaces, migrations, or operational risks:

  - Hosted scheduled full-repository secret scans remain blocking but no longer require Python,
    pre-commit, or Go.
  - GitLab ordinary gitleaks should spend less time in package bootstrap because Alpine installs the
    remaining system tools through `apk`.
