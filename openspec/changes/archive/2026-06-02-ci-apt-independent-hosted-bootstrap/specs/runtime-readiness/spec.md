## MODIFIED Requirements

### Requirement: Canonical Host Env Readiness Requires Import-Ready Locked Requirements

Canonical host-env readiness surfaces MUST treat the pixi interpreter and the locked dev
requirements as one readiness boundary for repo command-plane startup.

#### Scenario: hosted non-portability jobs stay on the authority default Python

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares runtime default Python
  3.12
- AND a hosted GitLab or GitHub CI job is not an explicit Python portability matrix job
- WHEN CI template policy tests evaluate hosted job runtime setup
- THEN GitLab default jobs MUST inherit the authority default Python container image
- AND the hosted GitLab default image MAY use the non-slim authority default image when bootstrap
  tool availability is part of the proof-lane contract
- AND GitHub non-matrix jobs that set up Python MUST use the authority default Python version
- AND only explicit portability matrix jobs MAY use the authority-declared portability lanes
