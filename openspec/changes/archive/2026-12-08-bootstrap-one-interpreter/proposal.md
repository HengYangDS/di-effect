# Proposal

## Why

Change `python-range-314` left the toolchain one interpreter, Python 3.14.10. The `bootstrap` task
of `.config/mise/config.toml` still names it `{{tools.python[0].path}}`, the form mise gives a tool
with several versions. With one version, mise's template variable `tools.python` is that one tool,
not a list, so the task does not render and `mise run bootstrap` stops before it creates the
environment. Both CI pipelines run that task first, so neither can test a head that carries it. The
full proof does not run the task, so it passed.

## What Changes

- The `bootstrap` task names the interpreter `{{tools.python.path}}`, the form for one version.
- The comment above the interpreter list says that a second interpreter turns `tools.python` into
  a list, so the task changes with it.
- A unit test ties the form the task uses to the number of interpreters the toolchain declares.
- The requirement on the supported Python range covers the repository's declared environment
  setup as well as its test suite.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `package-isolation`: the requirement "Packages Declare The Supported Python Range" names the
  declared environment setup and gains a scenario for it.

## Impact

- `.config/mise/config.toml`: one task line and one comment line.
- `tests/unit/repository/test_interpreter_matrix.py`: one test.
- `mise run bootstrap` works again, locally and in both CI pipelines. No package, dependency or API
  changes.
- Out of scope: running the environment setup inside the full proof.
