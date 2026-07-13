# Design: Bind Local Matrix Cells To Selected Python Runtimes

---

## Context

The public di-effect wrapper intentionally re-execs under the canonical Pixi host environment. A
matrix child needs a different interpreter by design, so passing a selected executable to a command
builder that intentionally ignores it cannot prove portability.

---

## Goals / Non-Goals

**Goals:**

- Retain di-effect test run as the executable entrypoint.
- Scope the selected interpreter override to each matrix child environment.
- Make the selected-interpreter contract directly regression-tested.

**Non-Goals:**

- Do not allow external Python for ordinary local command-plane runs.
- Do not introduce a second matrix runner or a direct repo-module execution path.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Official proposal, delta-spec, validation, and archive lifecycle.

- Repo-local extensions retained:

  - The repository command-plane wrapper and local matrix runner.

- Rejected parallel workflow:

  - Direct python -m invocation bypasses command-plane governance and is rejected by execution
    boundary policy.

---

## Decisions

- The matrix command remains di-effect test run.
- The child environment sets DI_EFFECT_PYTHON to the selected executable and explicitly scopes
  DI_EFFECT_ALLOW_EXTERNAL_PYTHON=1 to that child only.
- No parent environment mutation or global policy exception is introduced.

---

## Risks / Trade-offs

- External interpreter admission is necessary for the proof cell. Its process-local environment,
  explicit test, and full matrix evidence bound the exception.

---

## Migration Plan

- Add the failing focused contract test.
- Bind the selected interpreter in the matrix child environment.
- Run focused tests and the full local 3.12/3.13/3.14 matrix.
- Revert the scoped bindings if any matrix cell cannot execute.

---

## Open Questions

- None.
