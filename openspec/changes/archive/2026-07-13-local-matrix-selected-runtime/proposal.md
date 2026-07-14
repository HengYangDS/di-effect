# Proposal: Bind Local Matrix Cells To Selected Python Runtimes

---

## Why

The local matrix selected Python 3.12, 3.13, and 3.14 executables but constructed a bare
command-plane command. The wrapper consequently selected its canonical Python 3.12 host runtime, so
green matrix rows did not prove execution under the selected interpreter.

The command plane remains the only public invocation surface. The matrix must bind the selected
interpreter in the child environment rather than bypass that boundary with a direct module command.

---

## What Changes

In scope:

- Bind each local matrix child process to its selected interpreter through DI_EFFECT_PYTHON.
- Limit the external-interpreter allowance to the matrix child environment.
- Preserve the canonical di-effect test run command-plane invocation.
- Add focused regression coverage and run the 3.12/3.13/3.14 local matrix.

Out of scope:

- Changing the command-plane default host interpreter.
- Relaxing the normal local DI_EFFECT_PYTHON admission rule outside the matrix runner.
- Changing hosted CI or contacting GitLab.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- proof-lane-execution: subject=local-matrix-selected-interpreter-binding; reuse=extend; change=each
  local portability matrix child binds its selected interpreter while retaining the canonical
  command-plane surface; facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - packages/di-effect-tooling/src/di_effect_tooling/tests/matrix/execution.py
  - tests/unit/di_effect_tooling/tests/matrix/test_tox.py
  - openspec/specs/proof-lane-execution/spec.md

- Interfaces, migrations, or operational risks:

  - The matrix child gains two scoped environment variables; ordinary command-plane calls retain
    their existing interpreter admission behavior.
