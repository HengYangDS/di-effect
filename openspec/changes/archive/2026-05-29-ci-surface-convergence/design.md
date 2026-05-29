# Design: CI Surface Convergence

## Decision

Split `.config/ci` by artifact role:

- `scripts/`: executable shell helpers invoked by hosted and local CI.
- `templates/hosted/`: source templates projected into `.github/workflows/ci.yml` and
  `.gitlab-ci.yml`.
- `emulators/`: local Act and gitlab-ci-local pipeline definitions.
- `policies/`: static CI policy data.

Add `.config/ci/scripts/install_python_dependencies.sh` as the single Python dependency bootstrap
owner. Hosted GitLab, hosted GitHub, local Act, and local GitLab emulator configs call that script
instead of embedding separate pip or uv install commands.

## Retry Boundary

The installer retries these operations within a bounded attempt budget:

- bootstrapping `pip` and `uv`;
- installing requirements through `uv pip install --system` when `uv` is present;
- installing requirements through pip when `uv` is absent;
- direct pip install calls such as `pre-commit`.

The retry exists at the dependency-download boundary. It does not hide test, policy, docs, or
runtime check failures because those commands run after dependency installation succeeds.

## Runtime Boundary

The installer uses the active `python` command unless `DI_EFFECT_CI_INSTALL_PYTHON` is explicitly
set by a caller such as the optional pydantic isolated venv. Non-portability jobs still run
`.config/ci/scripts/check_python_runtime.sh` and must resolve Python 3.12. Portability jobs keep
`DI_EFFECT_CI_PYTHON_MATRIX=1` and validate the matrix Python version.

## Rejected Alternatives

- Keep inline retry snippets in each YAML file: rejected because it duplicates retry semantics and
  keeps `.config/ci` as a filename-based contract.
- Retry only `uv`: rejected because hosted CI still uses pip for bootstrap tools and direct helper
  installs.
- Preserve top-level shell wrappers for old paths: rejected because caller-preservation shells add a
  second executable surface instead of converging callers.
