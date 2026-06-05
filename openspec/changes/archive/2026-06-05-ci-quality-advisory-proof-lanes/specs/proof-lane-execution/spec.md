# proof-lane-execution Delta

## MODIFIED Requirements

### Requirement: Hosted CI Heavy Lanes Are Path-Aware And Non-Serialized

Hosted CI proof lanes MUST preserve an always-on safety floor while allowing heavyweight lanes to
avoid unrelated startup work and artificial policy-stage serialization.

#### Scenario: hosted jobs declare bounded time budgets

- GIVEN hosted GitHub or GitLab proof jobs are generated from tracked templates
- WHEN a job runs on a shared hosted runner
- THEN the job MUST declare an explicit timeout budget appropriate to that lane
- AND the timeout budget MUST NOT replace the lane's normal proof command

#### Scenario: GitHub diff-aware lanes fetch full history

- GIVEN a GitHub hosted proof lane resolves base and head refs for diff-aware checks
- WHEN checkout runs before repository commands
- THEN the checkout step MUST fetch full history
- AND the lane MUST keep using repository-owned diff and policy commands after checkout

#### Scenario: hosted test lanes feed advisory quality from coverage JSON

- GIVEN hosted GitHub or GitLab test lanes run the general repository test command
- WHEN the test command completes
- THEN it MUST write coverage JSON for downstream advisory quality checks
- AND the advisory quality command MUST consume that coverage JSON without turning the general test
  lane into the repository-wide coverage fail-under gate

#### Scenario: tox lint delegates to repo-owned quality wrappers

- GIVEN an operator runs the `tox` lint environment
- WHEN lint commands execute
- THEN Ruff and mypy MUST run through `di-effect repo check quality` wrappers
- AND direct tool entrypoints MUST NOT become a second lint authority for tox

#### Scenario: quality wrapper baselines remove retired broad ignores

- GIVEN repository-owned mypy quality wrappers evaluate the active Python 3.12+ codebase
- WHEN mypy configuration is maintained
- THEN broad historical ignore patterns MUST be removed when the current dependency stack no longer
  needs them
- AND remaining ignore entries MUST be targeted to third-party modules without shipped type
  information
