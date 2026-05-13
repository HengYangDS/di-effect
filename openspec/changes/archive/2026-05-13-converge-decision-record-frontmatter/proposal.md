# Proposal: Converge Decision Record Frontmatter

---

## Why

ADR and DEC primary records are supposed to share one lifecycle, but the current authority surfaces
still disagree. Historical change evidence and templates already moved ADRs toward DEC-style
frontmatter, while the live operating model still says ADR frontmatter may remain old DocOS
frontmatter and the checker only validates a subset of the canonical fields.

That split makes the decision system look governed while allowing missing machine metadata to pass.
The fix is to make ADR and DEC primary records use one canonical decision frontmatter schema, keep
body metadata as the human-readable mirror, and make checks fail on partial schema drift.

---

## What Changes

In scope:

- Require the same canonical decision frontmatter keys for primary ADR and DEC records.
- Validate frontmatter `date`, `decision_version`, `decision_changed`, and `record_reviewed` against
  body metadata.
- Validate frontmatter supersession fields against body metadata after normalizing path and ID forms
  to canonical decision IDs.
- Require non-empty frontmatter `owner` and `summary`, while allowing empty supersession and link
  fields when no edge or implementation link exists.
- Update the Decision Record Operating Model, ADR README, and templates so the documented mechanism
  matches the checked mechanism.
- Repair existing primary records that are missing canonical frontmatter keys.

Out of scope:

- Changing ADR or DEC subject authority boundaries.
- Renumbering or semantically rewriting existing decisions.
- Publishing a remote branch.
- Replacing the official OpenSpec lifecycle.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=decision-record-frontmatter; reuse=extend; change=ADR and DEC
  primary records use one canonical machine-readable frontmatter schema that mirrors body decision
  metadata and rejects old generic DocOS primary headers; facet:lifecycle=validation,authoring;
  facet:surface=docs,cli; facet:consumer=human,agent,hybrid

---

## Impact

- Affected code/tests:

  - `di-effect docs check quality adr-metadata`
  - `di-effect docs check quality dec-metadata`
  - `di-effect docs decision update`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/decision_records.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/adr_metadata.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/dec_metadata.py`
  - `tests/unit/di_effect_tooling/docs/quality/test_decision_records.py`

- Interfaces, migrations, or operational risks:

  - Existing primary records with partial frontmatter must be repaired before stricter checks land.
  - Editorial schema repairs update `Record Review Date` only when the primary record itself
    changes; they do not increment semantic `Decision Version`.
