# Delta for proof-lane-execution

---

## ADDED Requirements

### Requirement: GitLab Arm64 Legacy Compat Bootstrap Uses Tracked DuckDB Constraints

GitLab compatibility lane bootstrap MUST apply a tracked `duckdb` constraint overlay for Linux
arm64 Python 3.7 and 3.8 installs so cold caches resolve a wheel-backed release instead of
triggering an unbounded source build.

#### Scenario: arm64 legacy compat lane installs dev requirements

- GIVEN a GitLab `python-compat` job runs on a Linux `aarch64` or `arm64` runner
- AND `PYTHON_VERSION` is `3.7` or `3.8`
- WHEN the shared `before_script` installs `.config/requirements/requirements-dev.txt`
- THEN the install command MUST also apply the tracked
  `.config/requirements/requirements-gitlab-python-compat-aarch64.txt` constraints file
- AND the constrained install MUST keep the legacy compat lane on a wheel-backed `duckdb` release

#### Scenario: unaffected lanes keep default bootstrap behavior

- GIVEN the shared GitLab bootstrap runs on a non-arm64 runner or with `PYTHON_VERSION` outside
  `3.7` and `3.8`
- WHEN dev requirements install
- THEN the bootstrap MUST continue using the default requirements file without the legacy `duckdb`
  constraint overlay
- AND the rest of the compatibility matrix MUST remain enabled
