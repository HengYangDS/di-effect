# Design: Examples Output Scope Convergence

---

## Context

`examples._runtime.output.example_module_output` already exists and is used by newer example
support modules. Several cataloged public modules still import `example_output` directly and repeat
their module identity as strings.

---

## Goals / Non-Goals

**Goals:**

- Make public example output scopes derived from module identity.
- Add a catalog-based test that blocks direct `example_output(...)` calls in public examples.
- Keep private support modules free to use lower-level output helpers where needed.

**Non-Goals:**

- Change payload summary output.
- Rename modules or alter workflow catalog entries.
- Remove all tutorial-style section headings in this phase.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official archive`
  - `di-effect repo openspec official validate --all`

- Repo-local extensions retained:

  - examples integration tests as changed-scope proof
  - `example_catalog.py` as executable public example inventory

- Rejected parallel workflow:

  - A second output-scope registry is rejected because the module path already owns public example
    identity.

---

## Decisions

- Restrict enforcement to cataloged public Python examples. Private `_...` modules can still use
  explicit scopes when one private support package emits for a public wrapper.
- Keep `emit_payload_summary(...)` unchanged because payload examples use it at process-entry
  boundaries, not as an internal console emitter.

---

## Risks / Trade-offs

- Risk: derived scopes change exact logger names for some examples.
  Mitigation: workflow proof checks behavior through exit codes and payloads, not hard-coded logger
  names.

---

## Migration Plan

- Replace public-example `example_output(...)` imports/calls with `example_module_output(__name__)`.
- Add AST test coverage.
- Validate examples workflow and OpenSpec archive.

---

## Open Questions

- None.
