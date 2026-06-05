# Design: agent-harness-dossier-consistency

---

## Boundary

The checker stays deterministic. It does not try to interpret arbitrary prose. It only blocks
explicit stale phrases that are known to contradict a closed residue row.

---

## Rule

For each residue row whose status is `closed`, the checker reads `authority.analysis_dossier`. If
the dossier contains a phrase registered as stale for that residue id, the check fails.

This keeps the machine map as the source of truth while making the human dossier unable to preserve
old "future work" statements for already-closed work.

---

## Non-Goals

- Do not enforce every open question against the residue ledger.
- Do not ban normal future-oriented prose that is not tied to closed residue.
- Do not create a second dossier schema.
