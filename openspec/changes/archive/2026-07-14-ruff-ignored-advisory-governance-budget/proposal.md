# Proposal: Restore Strict Ruff Advisory No-Growth

---

## Why

Protected submit-branch validation finds one ignored Ruff advisory more than the configured
no-growth budget for `packages/di-effect-governance`. The excess comes from a newly added overlong
message in the Python 3.12 epoch owner, not from an intentional quality-policy change.

The repository must remove the new diagnostic at its source so strict proof remains trustworthy.

---

## What Changes

In scope:

- Split the overlong Python epoch validation message without changing its value or runtime behavior.
- Prove that strict ignored-advisory budgets have no violations after the repair.
- Record the required agent-harness exclusion because the active OpenSpec carrier changes no
  agent-harness behavior, authority, or mapped surface.

Out of scope:

- Changing Ruff selectors, advisory budgets, quality-policy configuration, or public APIs.
- Broad cleanup of pre-existing ignored Ruff diagnostics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `proof-baseline`: subject=strict-ruff-advisory-no-growth; reuse=extend; change=the strict proof
  lane retains its configured no-growth advisory budget when a governed owner is modified;
  facet:lifecycle=validation; facet:surface=cli; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-governance/src/di_effect_governance/epoch/python312.py`
  - `di-effect repo check quality strict-audits --mode ruff-ignored-advisory`
  - `di-effect test run --fast tests/unit/di_effect_governance/test_python312_epoch.py`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `docs/_meta/fact_ledger.json`

- Interfaces, migrations, or operational risks:

  - No public interface or migration changes. The only risk is unintentionally changing the emitted
    blocker reason, which focused epoch tests and a minimal diff guard against.
