## MODIFIED Requirements

### Requirement: Governance Runtime Surface Decisions Are Policy-Owned

Runtime readiness MUST expose CI Python defaults, optional dependency posture, CLI framework
replacement boundaries, and `.config/ci` role layout as machine-checkable policy facts rather than
operator-memory decisions.

#### Scenario: hosted non-portability jobs stay on the root default Python

- GIVEN root policy declares `tool.di_effect.python.default`
- AND a hosted GitLab or GitHub CI job is not an explicit Python portability matrix job
- WHEN CI template policy tests evaluate hosted job runtime setup
- THEN GitLab non-matrix jobs MUST inherit the root default Python container image when they use a
  Python image
- AND GitHub non-matrix jobs that set up Python MUST use the root default Python version
- AND only explicit portability matrix jobs MAY use the full supported Python range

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

- GIVEN root Python policy, config-layout policy, optional dependency policy, CLI framework policy,
  hosted CI templates, generated hosted CI projections, and local emulator configs exist
- WHEN `di-effect repo check config ci-runtime-policy` runs
- THEN it MUST validate non-portability CI Python defaults from `tool.di_effect.python.default`
- AND it MUST validate portability matrix Python override posture
- AND it MUST validate Pydantic optionality and Cyclopts replacement gates from their existing
  policy owners
- AND it MUST validate `.config/ci` role-layout facts from config-layout policy
- AND it MUST NOT introduce a second Python-version, Pydantic, CLI-framework, or CI-layout SSOT
