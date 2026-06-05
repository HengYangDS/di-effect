# Design: harness-research-ledger-consistency

---

## Boundary

The defect is a consistency gap between the harness residue ledger and the root research ledger. The
dossier status remains `Candidate` because the research lifecycle says dossier state is
non-normative and belongs to the study, while promoted findings move into owner surfaces.

---

## Check Shape

The existing stale dossier check is already phrase-bound: a residue row must be accepted or closed,
and a known stale phrase must appear in a known research surface. This change extends that model to
`docs/studies/README.md` for the agent harness row instead of adding broad semantic parsing.

The check intentionally does not attempt to decide whether every root-ledger sentence is current. It
only blocks phrases that are directly contradicted by settled residue rows:

- `wide-harness-coverage-principle` blocks stale OpenSpec-promotion wording after acceptance.
- `agent-harness-doctor` blocks stale future-doctor wording after closure.

---

## Non-Goals

- Do not make `docs/studies` normative.
- Do not change the harness map schema.
- Do not introduce a generated research ledger in this slice.
