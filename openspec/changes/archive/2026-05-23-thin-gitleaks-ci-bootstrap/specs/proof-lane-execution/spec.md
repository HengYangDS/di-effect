# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Hosted Gitleaks Uses Full Config Manual Stage

Hosted scheduled gitleaks proof lanes MUST invoke the pre-commit `gitleaks` hook from
`.pre-commit-config.yaml` at the `manual` hook stage before the hosted binary scan runs. Ordinary
hosted gitleaks proof lanes MAY skip that pre-commit full scan and rely on the hosted binary
commit-range scan. The local `di-effect repo check quality gitleaks` command MUST construct the same
pre-commit config/stage contract and MUST provide a pre-commit-only validation mode when binary
scanning is proved by a separate lane.

#### Scenario: GitLab hosted gitleaks pre-commit step selects the full config

- GIVEN the GitLab hosted gitleaks job runs its scheduled pre-commit step
- WHEN it invokes the `gitleaks` hook
- THEN it MUST select `.pre-commit-config.yaml`
- AND it MUST target the `gitleaks` hook
- AND it MUST pass `--hook-stage manual`

#### Scenario: GitHub hosted gitleaks pre-commit step selects the full config

- GIVEN the GitHub hosted gitleaks job runs its scheduled pre-commit step
- WHEN it invokes the `gitleaks` hook
- THEN it MUST select `.pre-commit-config.yaml`
- AND it MUST target the `gitleaks` hook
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
