# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Gitleaks Uses Shared Config Across Hosted And Local Lanes

Hosted gitleaks proof lanes MUST use the gitleaks binary with `.gitleaks.toml` for both scheduled
full-repository scans and ordinary commit-range scans. The local
`di-effect repo check quality gitleaks` command MUST construct the repository pre-commit
config/stage contract and MUST provide a pre-commit-only validation mode when binary scanning is
proved by a separate lane.

#### Scenario: GitLab hosted gitleaks uses shared binary config

- GIVEN the GitLab hosted gitleaks job runs
- WHEN it invokes gitleaks
- THEN it MUST use the gitleaks binary
- AND it MUST pass `--config .gitleaks.toml`
- AND it MUST NOT invoke `pre-commit run gitleaks`

#### Scenario: GitHub hosted gitleaks uses shared binary config

- GIVEN the GitHub hosted gitleaks job runs
- WHEN it invokes gitleaks
- THEN it MUST use the gitleaks binary
- AND it MUST pass `--config .gitleaks.toml`
- AND it MUST NOT invoke `pre-commit run gitleaks`

#### Scenario: Local gitleaks command proves the same pre-commit contract

- GIVEN an operator runs `di-effect repo check quality gitleaks --skip-binary`
- WHEN the local command builds its pre-commit command
- THEN it MUST use `.pre-commit-config.yaml`
- AND it MUST target the `gitleaks` hook at the `manual` stage
- AND it MUST skip binary resolution and binary report generation

#### Scenario: Template and hook metadata drift is front-loaded

- GIVEN a hosted template, generated hosted projection, local gitleaks command, or `.gitleaks.toml`
  config path changes
- WHEN focused unit tests run
- THEN they MUST fail if hosted gitleaks no longer uses the shared binary config
- AND they MUST fail if the local gitleaks pre-commit command no longer matches the full-config
  manual-stage hook contract

## RENAMED Requirements

### Requirement: Gitleaks Uses Shared Config Across Hosted And Local Lanes

- FROM: GitLab hosted gitleaks pre-commit step selects the full config
- TO: GitLab hosted gitleaks uses shared binary config
- Reason: Hosted GitLab no longer invokes the gitleaks pre-commit hook; it proves the same
  `.gitleaks.toml` policy through direct binary execution.
- FROM: GitHub hosted gitleaks pre-commit step selects the full config
- TO: GitHub hosted gitleaks uses shared binary config
- Reason: Hosted GitHub no longer invokes the gitleaks pre-commit hook; it proves the same
  `.gitleaks.toml` policy through direct binary execution.
