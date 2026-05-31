# Delta for runtime-readiness

---

## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions. Python runtime epoch policy MUST be declared in the existing Python
portability authority policy, and package/CI runtime surfaces MUST project from that authority
without redefining Python 3.13 or Python 3.14 as the non-portability runtime default.

#### Scenario: hosted non-portability jobs stay on the authority default Python

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares runtime default Python
  3.12
- AND a hosted GitLab or GitHub CI job is not an explicit Python portability matrix job
- WHEN CI template policy tests evaluate hosted job runtime setup
- THEN GitLab non-matrix jobs MUST inherit the authority default Python container image when they
  use a Python image
- AND GitHub non-matrix jobs that set up Python MUST use the authority default Python version
- AND only explicit portability matrix jobs MAY use the authority-declared portability lanes

#### Scenario: Python package policy mirrors the runtime authority

- GIVEN `.config/tooling/repo/python_portability_authority.toml` declares Python 3.12 as both the
  runtime floor and the default runtime
- AND it declares Python 3.12, Python 3.13, and Python 3.14 as portability lanes
- WHEN `di-effect repo check config ci-runtime-policy` evaluates `pyproject.toml`
- THEN `tool.di_effect.python.min` and `tool.di_effect.python.default` MUST match the authority
  runtime floor/default
- AND `tool.di_effect.python.ruff`, `tool.di_effect.python.mypy`, and `tool.di_effect.python.ty`
  MUST match the authority runtime floor
- AND `tool.di_effect.python.max` MUST match the highest authority-declared portability lane

#### Scenario: CI runtime helper resolves defaults from the authority

- GIVEN a CI job is not running in Python portability matrix mode
- WHEN `.config/ci/scripts/check_python_runtime.sh` computes the expected Python version
- THEN it MUST read the default runtime from
  `.config/tooling/repo/python_portability_authority.toml`
- AND it MUST reject a runtime that resolves to Python 3.13 or Python 3.14 unless the job is an
  explicit portability matrix lane

#### Scenario: pydantic optionality has an explicit promotion gate

- GIVEN Pydantic is used for runtime-present validation interop
- WHEN optional dependency policy is loaded
- THEN the policy MUST identify the owner package, optional extra, Pydantic 2 runtime family, and
  required validator callable
- AND moving Pydantic into a required dependency MUST require a live invariant, import-baseline
  proof, and dependency impact benchmark

#### Scenario: Cyclopts replacement remains benchmark-gated

- GIVEN Typer is the active repository CLI framework
- WHEN CLI framework policy is loaded
- THEN the policy MUST identify Cyclopts as a candidate framework with benchmark-required status
- AND migration MUST require command inventory parity, help/completion/exit-code parity, and
  benchmark evidence across supported Python minors

#### Scenario: CI config root is role-based policy

- GIVEN `.config/ci` owns hosted templates, project templates, local emulator configs, scripts, and
  policy data
- WHEN config-layout policy checks evaluate `.config/ci`
- THEN direct root files MUST be limited to `README.md`
- AND role directories MUST be declared by policy
- AND required CI helper, template, emulator, and policy files MUST exist under their role
  directories
- AND retired flat CI paths MUST be rejected before merge

#### Scenario: CI runtime policy check composes the existing owners

- GIVEN Python portability authority policy, package Python policy, config-layout policy, optional
  dependency policy, CLI framework policy, hosted CI templates, generated hosted CI projections, and
  local emulator configs exist
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN it MUST validate non-portability CI Python defaults from the authority runtime default
- AND it MUST validate portability matrix Python lanes from the authority portability lanes
- AND it MUST validate Pydantic optionality and Cyclopts replacement gates from their existing
  policy owners
- AND it MUST validate `.config/ci` role-layout facts from config-layout policy
- AND it MUST NOT introduce a new Python-version, Pydantic, CLI-framework, or CI-layout policy file
