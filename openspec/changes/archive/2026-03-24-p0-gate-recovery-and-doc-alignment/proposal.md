# Proposal: P0 Gate Recovery and Documentation Alignment

---

## Why

Between 2026-03-21 and 2026-03-24, large-scale documentation governance work
(DocOS restructuring, ADR renaming, registry regeneration) produced 664
uncommitted files that exceeded the autonomy budget (60 files), causing:

1. `run_policy` failure due to CLI framework violation in new script.
1. `run_doc_checks_fast` failure due to CHANGELOG EOF formatting.
1. Autonomy governor rejection (`changed_files=341 > budget=60`).
1. Blueprint documents (bp-008, bp-016) claiming "all green" while gates were
   actually failing.

1. `run_policy --mode fast --changed-only` degraded the BOM/line-ending check
   to a full-repository scan when changed-file targets grew too large for inline
   argv transport.

---

## What Changes

In scope:

- Fix `tier_dependencies.toml` plan-candidate paths for the renamed planning
  files.

- Fix the duplicate import in `run_autonomy_foundation_rollout.py`.
- Normalize horizontal-rule style in the affected blueprint documents.
- Reuse the existing changed-files manifest contract so `check_bom.py`
  preserves changed-only scope when inline target expansion exceeds the argv
  budget.

- Add regression tests for the manifest-scoped BOM fallback and the policy
  manifest writer.

- Update bp-008 and bp-016 so gate-status claims match verified reality.

Out of scope:

- Relaxing BOM or CRLF enforcement.
- Rewriting the broader changed-only execution model.
- Introducing a new manifest format outside the existing git helper contract.

---

## Impact

- Restores all policy gates to green.
- Aligns documentation claims with verified reality.
- Establishes precedent for batch-commit discipline during large refactors.
- Removes a false full-tree failure mode from changed-only policy execution by
  reusing existing manifest-scoped git helpers instead of weakening the BOM
  policy.
