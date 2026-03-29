---
id: CHG-20260228-ssot-docs-and-tooling-sync
status: accepted
owner: unassigned
date: 2026-02-28
summary: Added Sphinx-friendly docs mirrors for rules and guidelines.
links:
  spec:
  decision:
ssot_refs: []
---

# SSOT Docs and Tooling Sync

---

## Summary

- Added Sphinx-friendly docs mirrors for rules and guidelines.
- Rewired SSOT and ADR links to resolve within the docs tree.
- Updated data platform IO specs, streaming/pipeline steps, and related tests/examples.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [docs/](../../../../docs/) (SSOT, ADRs, rules mirror, release guidance, generated toctree)
- [packages/di-effect-cli/](../../../../packages/di-effect-cli/) (doctor commands/output)
- [packages/di-effect-data/](../../../../packages/di-effect-data/) (io_spec, pipeline, metadata, streaming)
- [packages/di-effect-stdlib/](../../../../packages/di-effect-stdlib/) (resource registry/resolver)
- [examples/](../../../../examples/) (PIT/CDC and quant scenarios)

---

## Spec Delta

- Docs mirror added for [rules/](../../../../rules/) to satisfy Sphinx crossrefs; canonical sources remain under
  [rules/](../../../../rules/).

---

## Risks

- Docs mirror requires periodic sync; ensure canonical rules remain the source of truth.

---

## Validation

- `python -m scripts.run.run_policy --mode fast` (policy-fast-20260228g)
- `python -m scripts.run.run_docs` (docs-build-20260228d)
- `python -m scripts.run.run_tests` (tests-full-20260228)

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
