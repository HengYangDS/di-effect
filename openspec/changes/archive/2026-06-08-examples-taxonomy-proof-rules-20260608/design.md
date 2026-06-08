# Design: Examples Taxonomy Proof Rules

---

## Context

`examples/` is a public capability projection surface, not a second architecture tree. Earlier
convergence created `EXAMPLE_CATALOG` and catalog-backed index projection, but topology rules such
as
"no `examples/solutions`" and "runtime artifacts stay under root `var/`" still needed stronger
changed-scope proof.

---

## Goals / Non-Goals

**Goals:**

- Make examples topology rejection executable in the existing examples integration test surface.
- Keep `example_catalog.py` as the sole workflow inventory owner.
- Extend the live repo ontology governance spec with the proof expectation.

**Non-Goals:**

- Add a second examples manifest.
- Move files or rename leaves in this phase.
- Change data-platform support claims.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official new change`
  - `di-effect repo openspec official validate --all`
  - `di-effect repo openspec official archive`

- Repo-local extensions retained:

  - `di-effect repo openspec archive-layout --check`
  - `di-effect repo openspec check live-spec-diff`
  - `tests/integration/examples/test_examples_index.py`

- Rejected parallel workflow:

  - A separate examples manifest is rejected because `example_catalog.py` already owns executable
    inventory facts.

---

## Decisions

- Extend the existing `repo-ontology-governance` capability instead of creating a new examples
  capability. The stable invariant is repository topology and projection ownership.
- Enforce topology through integration tests that inspect the tracked tree. This catches directory
  and catalog drift before workflow execution reaches runtime.
- Keep path classification local to the examples test surface for this phase. Broader reusable
  classification can be extracted only if another owner needs the same exact policy.

---

## Risks / Trade-offs

- Risk: Overly strict root allowlists can block legitimate future subject roots.
  Mitigation: future roots must first update the live ontology spec and catalog tests in one
  governed change.

---

## Migration Plan

- Add executable topology tests.
- Update the repo ontology delta spec.
- Validate examples tests and OpenSpec gates.

---

## Open Questions

- None.
