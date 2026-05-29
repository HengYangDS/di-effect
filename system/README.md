# System

This directory owns the repository governance kernel surface.

---

## Structure

- `tao.md`: source text for judgment, constitution, and compression.
- `routing.toml`: machine-readable subject routing and ownership mapping.
- `*.schema.json`: schemas for the kernel and routing contracts.

---

## Placement Rules

- Keep governing source text, routing rules, and machine-readable kernel contracts here.
- Put runtime facts, chronicles, reports, and evidence under `var/system/`, `var/reports/`, or
  `var/evidence/`.
- Put broader explanatory material in [`docs/`](../docs/), not beside kernel source files.
- Do not turn `system/` into a grab-bag for scripts, tool state, or historical residue.

---

## Semantic Adjacency

- Kernel truth lives here.
- Human explanation and rollout guidance live in [`docs/`](../docs/).
- Executable runtime state derived from the kernel lives in `var/system/`.

---

## References

- [tao.md](tao.md)
- [docs/operations/blueprint/bp-023-subject-transition-kernel-blueprint.md][planning-subject-transition-kernel]
- [docs/guides/reference/repo-layout.md](../docs/guides/reference/repo-layout.md)

[planning-subject-transition-kernel]: ../docs/operations/blueprint/bp-023-subject-transition-kernel-blueprint.md
