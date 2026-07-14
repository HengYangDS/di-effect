## ADDED Requirements

### Requirement: Default pre-commit lanes reject staged credential ingress

Both the default fast lane and the canonical full lane MUST run a repository-versioned staged
gitleaks scan before accepting a commit. The staged scan MUST use `.gitleaks.toml`, redact any
matched value, and remain independent of workstation-only credential tooling.

#### Scenario: Default fast lane blocks a staged credential

- GIVEN the tracked commit hook selects `.pre-commit-fast.yaml`
- WHEN a staged file matches the active gitleaks policy
- THEN the `gitleaks-staged` pre-commit hook MUST reject the commit
- AND the diagnostic MUST NOT disclose the matched value.

#### Scenario: Full lane preserves manual full-tree scan

- GIVEN a maintainer invokes the canonical full configuration's manual gitleaks hook
- WHEN the secret-scan workflow runs
- THEN it MUST retain the existing manual gitleaks contract
- AND the staged guard MUST not require the macOS-only `credential-governance` executable.
