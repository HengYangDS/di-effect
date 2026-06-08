# Design: Examples Documentation Proof Matrix

---

## Context

`example_docs.py` already renders the public catalog block used by `examples/index.md`. The README
needs a coarser proof matrix for subject/leaf coverage, but that matrix should not become a second
hand-maintained inventory.

---

## Goals / Non-Goals

**Goals:**

- Derive the README proof matrix from `EXAMPLE_CATALOG`.
- Test the generated block with the existing examples integration test surface.
- Keep README narrative context while making proof coverage machine-checked.

**Non-Goals:**

- Generate the entire README.
- Change catalog entries or proof kinds.
- Add a new examples manifest.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `di-effect repo openspec official archive`
  - `di-effect repo openspec official validate --all`

- Repo-local extensions retained:

  - `example_docs.py` as a repo-local Markdown projection helper
  - examples integration tests for projection equality

- Rejected parallel workflow:

  - A standalone docs generator is rejected because the existing projection helper already owns
    examples Markdown blocks.

---

## Decisions

- Add one coarse proof matrix rather than replacing all README navigation. The matrix captures the
  facts most likely to drift: subject, leaf, entry count, proof kind, and workflow lane.
- Keep row order in catalog order so the matrix follows the executable inventory.

---

## Risks / Trade-offs

- Risk: README keeps some hand-written tables.
  Mitigation: the new proof matrix owns proof coverage; narrative tables remain explanatory lookup
  aids only.

---

## Migration Plan

- Extend `example_docs.py`.
- Add the README `DOC-AUTO` block.
- Validate with focused examples tests and OpenSpec gates.

---

## Open Questions

- None.
