# Delta for proof-lane-execution

---

## MODIFIED Requirements

### Requirement: Hosted Python Portability Lanes Stay Version-Compatible

Hosted Python portability lanes MUST bootstrap and execute with dependencies and planning behavior
that match the proof lanes that actually execute those tools. Hosted and local CI portability
matrices MUST derive their Python lane set from the runtime lanes declared by
`.config/tooling/repo/python_portability_authority.toml`.

#### Scenario: portability matrices include exactly the authority-declared Python versions

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares portability lanes Python
  3.12, Python 3.13, and Python 3.14
- WHEN hosted GitHub, hosted GitLab, local GitHub emulator, and local GitLab emulator portability
  matrix jobs are evaluated
- THEN every portability matrix MUST include exactly Python 3.12, Python 3.13, and Python 3.14
- AND no non-portability default job MAY use Python 3.13 or Python 3.14 as its default runtime
