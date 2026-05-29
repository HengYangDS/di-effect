# Design: CI Python Runtime Default

## Decision

Keep Python 3.12 as the default command-plane runtime for CI jobs that are not explicit portability
matrix lanes. Keep 3.12, 3.13, and 3.14 coverage only in the portability matrix.

## Mechanism

Add `.config/ci/check_python_runtime.sh` as a small POSIX shell check. The script reads
`tool.di_effect.python.default` from `pyproject.toml` unless `DI_EFFECT_CI_PYTHON_MATRIX=1`, in
which case it requires `PYTHON_VERSION`. It validates both `python` and `DI_EFFECT_PYTHON`.

GitLab runs the check in shared bootstrap and again after docs installs Node. GitHub runs the same
check in its shared dependency-install step and in the portability matrix step with the matrix
version.

## Reuse

Reuse existing CI templates, generated hosted CI files, and bootstrap tests. Do not introduce a new
runtime registry or a second Python policy authority.
