---
id: CHG-20260307-quality-inventory-mdformat-convergence
status: accepted
owner: unassigned
date: 2026-03-07
summary: Added missing SSOT registry entries for reference guides 19 and 20.
links:
  spec:
  decision:
ssot_refs: []
---

# 2026-03-07 Quality Inventory Mdformat Convergence

---

## Summary

- Added missing SSOT registry entries for reference guides 19 and 20.
- Converted multi-line inline command snippets in change logs to fenced code blocks.
- Fixed skill front matter YAML by moving long `description` into a block scalar.
- Aligned quality inventory generation with repository mdformat rendering policy.

**From Scope:**

- Updated:

  - `docs/ssot/REGISTRY.md`
  - [openspec/changes/archive/2026-03-05-quality-inventory-allowlist-sync/](../2026-03-05-quality-inventory-allowlist-sync)
  - [openspec/changes/archive/2026-03-05-quality-inventory-governance-sync/](../2026-03-05-quality-inventory-governance-sync)
  - [openspec/changes/archive/2026-03-06-ty-baseline-governance-policy-and-reporting/](../2026-03-06-ty-baseline-governance-policy-and-reporting)
  - [openspec/changes/archive/2026-03-06-ty-wave-plan-execution-closure/](../2026-03-06-ty-wave-plan-execution-closure)
  - [openspec/changes/archive/2026-03-07-cross-platform-policy-and-gate-zero-closure/](../2026-03-07-cross-platform-policy-and-gate-zero-closure)
  - [skills/di-effect-agentic-team-bootstrap/SKILL.md](../../../../skills/di-effect-agentic-team-bootstrap/SKILL.md)
  - [scripts/generate/generate_quality_tool_inventory.py](../../../../scripts/generate/generate_quality_tool_inventory.py)

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- None.

---

## Spec Delta

- `check_doc_registry` path-targeted validation now has complete registry coverage
  for new reference guide documents.

- `check_markdown_line_breaks` and markdownlint constraints are preserved by
  replacing cross-line inline code with fenced blocks.

- `generate_quality_tool_inventory` now formats Markdown output through
  `di_effect_tooling.docs.mdformat.format_markdown`, removing drift between
  inventory generation and mdformat policy checks.

---

## Risks

- None.

---

## Validation

- `python -m pytest --no-cov -q tests/unit/scripts/test_generate_quality_tool_inventory.py`
- `python scripts/checks/check_markdown_line_breaks.py --no-cache`
- `python scripts/checks/check_markdown_lint.py --no-cache`
- `python -m scripts.generate.generate_quality_tool_inventory --check`
- `python -m scripts.run.run_policy --mode full`

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
