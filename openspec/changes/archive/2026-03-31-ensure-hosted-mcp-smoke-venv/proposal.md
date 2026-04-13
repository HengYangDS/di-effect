# Proposal: Ensure hosted MCP smoke venv

## Why

The hosted OpenSpec smoke lane now has a repo-bootstrapped wrapper, but hosted CI still assumes the
repo-local MCP config and MCP Python environment are already ready. That is too implicit for a
governed proof lane: the hosted smoke step should prepare the repo-local MCP config and ensure the
MCP venv before invoking smoke.

Without that preparation, hosted smoke can fail for environment reasons that are unrelated to the
OpenSpec-sensitive diff it is meant to validate.

______________________________________________________________________

## What Changes

- Update hosted GitHub Actions and GitLab CI OpenSpec-sensitive smoke snippets to sync the
  repo-local MCP config before smoke execution.
- Require hosted smoke to ensure the MCP venv and use the tracked repo-local MCP config file
  directly when invoking the wrapper.
- Extend CI template consistency policy and targeted tests so both preparation commands remain part
  of the shared hosted-smoke contract.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted OpenSpec-sensitive MCP smoke MUST prepare the repo-local MCP
  config, ensure the MCP venv, and invoke the repo-bootstrapped smoke wrapper against the tracked
  repo-local MCP config file, and the shared hosted CI template policy MUST retain those
  preparation commands across GitHub Actions and GitLab CI; facet:lifecycle=validation,runtime;
  facet:surface=cli,mcp,docs; facet:execution=host; facet:consumer=agent,hybrid;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [.github/workflows/ci.yml](../../../../.github/workflows/ci.yml)
- [.gitlab-ci.yml](../../../../.gitlab-ci.yml)
- [.config/tooling/repo/ci_template_consistency.toml](../../../../.config/tooling/repo/ci_template_consistency.toml)
- [tests/unit/scripts/test_check_ci_template_consistency.py](../../../../tests/unit/scripts/test_check_ci_template_consistency.py)
