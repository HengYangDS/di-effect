---
id: CHG-20260305-doc-anchor-and-section-governance-hardening
status: accepted
owner: unassigned
date: 2026-03-05
summary: Corrected stale Markdown anchor links in research and examples documentation.
links:
  spec:
  decision:
ssot_refs: []
---

# Docs Anchor Integrity and Section Governance Hardening

---

## Summary

- Corrected stale Markdown anchor links in research and examples documentation.
- Extended doc checks to run a dedicated lychee local-anchor pass (`--scheme file --include-fragments`).
- Expanded section-governance checker with scoped exception registry, issue-code normalization,
  optional trend-baseline comparison, and richer per-file/per-directory atlas metadata.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [docs/studies/README.md](../../../../docs/studies/README.md)
- [examples/index.md](../../../../examples/index.md)
- [examples/data_fusion/README.md](../../../../examples/data_fusion/README.md)
- [scripts/\_internal/doc_checks.py](../../../../scripts/_internal/doc_checks.py)
- [scripts/checks/check_section_governance.py](../../../../scripts/checks/check_section_governance.py)

---

## Spec Delta

- Doc validation now separates external-link checks and local-fragment anchor checks, reducing
  silent anchor drift.

- Section-governance policy can now consume a dedicated exceptions registry
  (`.config/tooling/repo/section_governance_exceptions.toml`) with owner/reason/expiry semantics.

- Section-governance reporting now tracks suppression counts and trend deltas for regression gating.

---

## Risks

- Medium: new section-governance CLI/options and atlas schema changes require test/consumer
  alignment.

- Low: stricter anchor validation can surface pre-existing local fragment defects in docs.

---

## Validation

- `python -m pytest tests/unit/scripts/test_check_section_governance.py -q`
- `python -m pytest tests/unit/scripts/test_doc_checks_mermaid_command.py -q`
- `python -m pytest tests/unit/scripts/test_run_doc_checks_fast.py -q`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- Add exception entries only with explicit owner/reason and short expiry.
- Treat fragment-link failures as documentation debt and fix anchors at source.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
