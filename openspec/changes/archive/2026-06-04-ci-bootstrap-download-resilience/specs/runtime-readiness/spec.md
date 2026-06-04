## ADDED Requirements

### Requirement: CI Bootstrap Downloads Are Cache-Owned

CI bootstrap helpers MUST keep Python package index selection and release-binary archive downloads
under repo-owned helpers so repeated external download stalls are blocked by template, emulator, and
helper contract tests before CI execution.

#### Scenario: Python dependency bootstrap binds pip and uv to one selected index

- GIVEN a hosted CI job runs the repo-owned Python dependency helper
- WHEN the helper bootstraps tools or installs locked requirements
- THEN it MUST derive `PIP_INDEX_URL` and `UV_DEFAULT_INDEX` from one selected CI package-index
  input
- AND uv-based requirements installs MUST pass the selected default index explicitly
- AND the helper MUST remain overridable by CI environment variables for provider-specific mirrors

#### Scenario: local emulators bind the selected package index before dependency install

- GIVEN a local GitLab or GitHub act emulator runs the fast proof lane
- WHEN it bootstraps Python dependencies through the repo-owned helper
- THEN it MUST set `DI_EFFECT_CI_PYTHON_INDEX_URL` before the helper runs
- AND the helper MUST bind pip and uv to that selected index

#### Scenario: release binary tools install through the shared cache helper

- GIVEN a hosted CI job needs a release binary such as `actionlint`, `taplo`, `shfmt`, or `gitleaks`
- WHEN the job bootstraps that tool
- THEN it MUST call the shared CI binary-tool helper
- AND the helper MUST download archives through the bounded retry download helper into a stable
  cache directory
- AND the executable MUST be linked into `var/tools/ci/bin`
- AND hosted template tests MUST reject inline archive extraction blocks that bypass the helper

### Requirement: GitLab Default Proof Lanes Avoid Pre-Check Apt Bootstrap

GitLab default proof lanes MUST use the active runtime-floor Python image rather than the slim image
so checkout bootstrap tools are available before repository-owned checks run.

#### Scenario: local GitLab emulator matches the hosted default proof image

- GIVEN the local GitLab fast emulator runs the default proof lane
- WHEN it starts from the configured CI image
- THEN it MUST use `python:3.12`
- AND the CI runtime policy checker MUST reject `python:3.12-slim` for that lane
- AND Python 3.13 and Python 3.14 MUST remain portability matrix images only
