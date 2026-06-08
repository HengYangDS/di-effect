# OpenSpec

This directory owns normative change modeling and live capability specifications for the repository.

---

## Structure

- `changes/`: active and archived change folders (`proposal.md`, `tasks.md`, `design.md`, delta
  specs).
- `specs/`: accepted live capability specs addressed by capability name.
- `schemas/`: repo-local OpenSpec schema extensions and generation metadata.
- `config.yaml`: project-level OpenSpec configuration.

---

## Placement Rules

- Put change intent, delta specs, and archive history here.
- Put durable architecture or process decisions in [`docs/decisions/adr/`](../docs/decisions/adr) or
  [`docs/decisions/dec/`](../docs/decisions/dec), not here.
- Put generated reports, rendered diffs, and validation outputs under `var/artifacts/openspec/` or
  `var/evidence/`.
- Do not add ad hoc status folders beside `changes/` and `specs/`.

---

## Semantic Adjacency

- `openspec/changes/<slug>/` owns one governed change from proposal through archive.
- `openspec/specs/<capability>/` owns the live behavior contract for one capability.
- Keep change-local context with the change; keep cross-change or cross-capability guidance in
  [`docs/`](../docs).

---

## References

- [changes/README.md](changes/README.md)
- [specs/README.md](specs/README.md)
- [docs/guides/reference/repo-layout.md](../docs/guides/reference/repo-layout.md)
