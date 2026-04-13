# Proposal: Bootstrap hosted MCP smoke entrypoint

## Why

Hosted CI currently treats the OpenSpec MCP smoke lane as one inline module invocation detail.
That is too implicit for a governed proof lane: the hosted entrypoint should not rely on ambient
module-path behavior or duplicate repo-bootstrap mechanics in each YAML surface.

The repository needs one tracked wrapper for hosted OpenSpec-sensitive smoke execution so GitHub
Actions and GitLab CI can invoke the same repo-bootstrapped path while keeping the diff-scoped
proof gate intact.

______________________________________________________________________

## What Changes

- Add one repo-bootstrapped `scripts.run.run_mcp_smoke` wrapper that forwards to the canonical MCP
  smoke command after applying the repository PYTHONPATH.
- Route the hosted GitHub Actions and GitLab CI OpenSpec-sensitive smoke snippets through that
  wrapper instead of invoking `di_effect_tooling.mcp smoke` inline.
- Extend the CI template consistency policy and targeted tests so the hosted wrapper remains part of
  the shared CI contract.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: change=hosted OpenSpec-sensitive proof lanes MUST invoke MCP smoke through
  one repo-bootstrapped wrapper instead of relying on inline module-path assumptions, and MUST keep
  the diff-scoped hosted smoke contract aligned across GitHub Actions, GitLab CI, and CI template
  policy; facet:lifecycle=validation,runtime; facet:surface=cli,mcp,docs; facet:execution=host;
  facet:consumer=agent,hybrid; facet:authority=repo-local

______________________________________________________________________

## Impact

- [scripts/run/run_mcp_smoke.py](../../../../scripts/run/run_mcp_smoke.py)
- [.config/ci/github-actions.yml.template](../../../../.config/ci/github-actions.yml.template)
- [.config/ci/gitlab-ci.yml.template](../../../../.config/ci/gitlab-ci.yml.template)
- [.github/workflows/ci.yml](../../../../.github/workflows/ci.yml)
- [.gitlab-ci.yml](../../../../.gitlab-ci.yml)
- [.config/tooling/repo/ci_template_consistency.toml](../../../../.config/tooling/repo/ci_template_consistency.toml)
- [tests/unit/scripts/test_run_mcp_smoke.py](../../../../tests/unit/scripts/test_run_mcp_smoke.py)
- [tests/unit/scripts/test_check_ci_template_consistency.py](../../../../tests/unit/scripts/test_check_ci_template_consistency.py)
