# Design: CI ShellCheck System Runtime

## Decision

Use the pre-commit local system hook for ShellCheck and make hosted CI responsible for installing
ShellCheck before the hook runs.

## Mechanism

`.config/ci/install_shellcheck.sh` uses the hosted runner package manager with bounded retry. It
uses `apt-get` on Debian or Ubuntu runners and `apk` on Alpine runners, then verifies that
`shellcheck` resolves on `PATH`.

The pre-commit configs keep `shellcheck --severity=style` but no longer ask pre-commit to build the
`shellcheck_py` package. That removes the build-time binary download that failed remotely while
preserving the lint boundary.

## Reuse

Reuse the existing CI download helper, CI binary directory, hosted template sync, and CI bootstrap
tests. Do not add a new tool registry or a second pre-commit orchestration layer.
