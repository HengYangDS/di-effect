# Design: Skill Opportunity History Snapshots

---

## Decision

Use the existing artifact publication helper `write_history_snapshot()` to write one timestamped
JSON snapshot beside `var/artifacts/skills/opportunities.json` after `skill-scan` writes the latest
JSON and Markdown reports.

---

## Rationale

This keeps the feedback loop small:

- `skill-scan` remains the only producer of skill-opportunity reports.
- `skill_evidence.py` can continue reading `var/artifacts/skills/history/**` without a second
  evidence registry.
- `--check` remains an artifact comparison path and does not mutate runtime history.

The history directory is under ignored `var/`, so snapshots preserve local chronicle evidence
without adding tracked churn.

---

## Alternatives Rejected

- Add a separate `skill-history` command. This would create another lifecycle surface for the same
  report and split authority.
- Track history snapshots. That would create noisy timestamped repository churn and make closeout
  less deterministic.
- Mine the live `opportunities.*` files. The live files are regenerated outputs and would amplify
  their own rows.

---

## Validation

- Focused unit tests for `skill-scan` write and check behavior.
- `skill-scan --check` and `skill-proof --check --fail-on-findings`.
- OpenSpec validation, archive-layout, live-spec-diff, and spec-deltas.
- Changed-scope policy.
