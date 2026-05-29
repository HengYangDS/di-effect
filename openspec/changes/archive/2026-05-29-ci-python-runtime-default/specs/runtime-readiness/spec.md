## MODIFIED Requirements

### Requirement: Hosted CI Bootstrap Uses Explicit Repository Wrapper And Python Contracts

Hosted CI and local CI emulation MUST resolve the repository `di-effect` wrapper and Python runtime
through explicit repository-owned contracts before running policy, pre-commit, test, or secret
scanning gates.

#### Scenario: non-portability CI jobs use the root default Python

- GIVEN a hosted or emulated CI job is not an explicit Python portability matrix job
- WHEN the job completes repository bootstrap or installs a secondary runtime such as Node
- THEN `python` MUST resolve to `tool.di_effect.python.default`
- AND `DI_EFFECT_PYTHON` MUST resolve to the same Python minor version
- AND an operating-system package manager installing `python3` or `python3.x` MUST NOT change the
  repository command-plane interpreter

#### Scenario: portability CI jobs use their matrix Python

- GIVEN a hosted or emulated CI job is an explicit Python portability matrix job
- AND the job declares `PYTHON_VERSION`
- WHEN the job completes repository bootstrap
- THEN `python` MUST resolve to `PYTHON_VERSION`
- AND `DI_EFFECT_PYTHON` MUST resolve to the same Python minor version
