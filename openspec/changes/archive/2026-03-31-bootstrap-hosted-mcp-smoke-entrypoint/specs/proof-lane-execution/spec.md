# Spec

______________________________________________________________________

## ADDED Requirements

### Requirement: Hosted OpenSpec Smoke Uses A Repo-Bootstrapped Entrypoint

Hosted proof lanes that run OpenSpec-sensitive MCP smoke MUST invoke one repository-owned wrapper
that bootstraps repo paths before delegating to the canonical MCP smoke command.

#### Scenario: GitHub Actions routes OpenSpec-sensitive smoke through the wrapper

- GIVEN the hosted GitHub Actions policy lane evaluates a diff that touches OpenSpec-sensitive paths
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST execute `python -m scripts.run.run_mcp_smoke --use-ai-config --servers openspec`
- AND the hosted YAML MUST keep the smoke step diff-scoped

#### Scenario: GitLab CI routes OpenSpec-sensitive smoke through the wrapper

- GIVEN the hosted GitLab policy lane evaluates a diff that touches OpenSpec-sensitive paths
- WHEN the OpenSpec MCP smoke step runs
- THEN the lane MUST execute `python -m scripts.run.run_mcp_smoke --use-ai-config --servers openspec`
- AND the hosted YAML MUST keep the smoke step diff-scoped

#### Scenario: Non-OpenSpec diffs skip hosted smoke

- GIVEN the hosted policy lane evaluates a diff that does not touch OpenSpec-sensitive paths
- WHEN the policy lane runs
- THEN the OpenSpec MCP smoke step MUST skip
- AND the hosted proof lane MUST continue through the remaining policy steps
