# Delta for Proof Lane Execution

---

## ADDED Requirements

### Requirement: Hosted Gitleaks Uses Full Config Manual Stage

Hosted gitleaks proof lanes MUST invoke the pre-commit `gitleaks` hook from
`.pre-commit-config.yaml` at the `manual` hook stage before any hosted binary delta scan runs. The
local `di-effect repo check quality gitleaks` command MUST construct the same pre-commit
config/stage command and MUST provide a pre-commit-only validation mode when binary scanning is
proved by a separate lane.

#### Scenario: GitLab hosted gitleaks pre-commit step selects the full config

- GIVEN the GitLab hosted gitleaks job runs its pre-commit step
- WHEN it invokes `di-effect repo pre-commit run`
- THEN it MUST pass `--pre-commit-config .pre-commit-config.yaml`
- AND it MUST pass `--hook gitleaks`
- AND it MUST pass `--hook-stage manual`

#### Scenario: GitHub hosted gitleaks pre-commit step selects the full config

- GIVEN the GitHub hosted gitleaks job runs its pre-commit step
- WHEN it invokes `di-effect repo pre-commit run`
- THEN it MUST pass `--pre-commit-config .pre-commit-config.yaml`
- AND it MUST pass `--hook gitleaks`
- AND it MUST pass `--hook-stage manual`

#### Scenario: Local gitleaks command proves the same pre-commit contract

- GIVEN an operator runs `di-effect repo check quality gitleaks --skip-binary`
- WHEN the local command builds its pre-commit command
- THEN it MUST use `.pre-commit-config.yaml`
- AND it MUST target the `gitleaks` hook at the `manual` stage
- AND it MUST skip binary resolution and binary report generation

#### Scenario: Template and hook metadata drift is front-loaded

- GIVEN a hosted template, generated hosted projection, local gitleaks command, or
  `.pre-commit-config.yaml` hook stage changes
- WHEN focused unit tests run
- THEN they MUST fail if the hosted gitleaks pre-commit command no longer matches the full-config
  manual-stage hook contract
