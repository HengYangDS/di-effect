# Proposal: Fix run_policy doc naming scope

## Intent

Align `run_policy` SSOT doc naming behavior with SSOT-02 by validating under `docs/ssot` instead of scanning `docs/` globally.

---

## Scope

In scope:

- Update `scripts/run/run_policy.py` to invoke:
  - `python scripts/checks/check_doc_naming.py --root docs/ssot [targets...]`

Out of scope:

- Changes to doc naming regex patterns.
- Renaming non-SSOT legacy documents.
- Any cadence or recurring task workflow updates.

---

## Approach

Use a minimal command-construction patch in policy step wiring so the existing `check_doc_naming` rule stays unchanged while execution root is fixed to SSOT.
