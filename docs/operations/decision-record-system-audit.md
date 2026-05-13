---
Status: Active
Date: 2026-05-12
---

# Decision Record System Audit

- **Status**: Active
- **Last Updated**: 2026-05-13
- **Scope**: ADR/DEC content, mechanism, generated surfaces, and policy gates
- **Owner**: Architecture Committee
- **Reference map**: [Docs Index](../README.md)

This audit records the 2026-05-12 and 2026-05-13 ADR/DEC repair batches. It is an evidence document:
the normative rules live in the
[Decision Record Operating Model](../guides/reference/decision-record-operating-model.md), the
primary decisions live in [`docs/adr/`](../adr/README.md) and [`docs/dec/`](../dec/README.md), and
generated inventory lives in [`docs/_meta/registry.toml`](../_meta/registry.toml).

---

## Audit Frame

| Question                                | Result                                                                              |
| --------------------------------------- | ----------------------------------------------------------------------------------- |
| Are ADR and DEC boundaries explicit?    | Yes; the operating model now separates architecture from process authority.         |
| Are versions machine-checkable?         | Yes; `Decision Version`, `Decision Change Date`, and latest ledger row are aligned. |
| Are superseded DECs active?             | No; DEC-002, DEC-005, DEC-006, and DEC-007 are archived.                            |
| Are implementation links bidirectional? | Yes; ADR and DEC link registries now validate forward and reverse tables.           |
| Are generated surfaces current?         | Yes; registry, catalog, and toctree are regenerated from current paths.             |

---

## Record Inventory

| Family | Accepted | Superseded | Primary Records | Navigation                                    |
| ------ | -------: | ---------: | --------------: | --------------------------------------------- |
| ADR    |       40 |          1 |              41 | README, ADR index, dependency map, code links |
| DEC    |        7 |          4 |              11 | README, dependency map, implementation links  |

---

## Findings Closed

| Finding                         | Repair                                                                             |
| ------------------------------- | ---------------------------------------------------------------------------------- |
| DEC active/archive drift        | Moved superseded DEC-002, DEC-006, and DEC-007 to `docs/dec/archive/`.             |
| Missing DEC navigation          | Added complete DEC README index, dependency map, and implementation link registry. |
| Implicit version semantics      | Replaced ambiguous history rows with `Decision Change Ledger` validation.          |
| Redundant version fields        | Removed primary-record `Latest Version`, body `Updated`, and body `Last Updated`.  |
| Frontmatter date ambiguity      | Replaced DEC `updated` with `decision_changed` and `record_reviewed`.              |
| DEC frontmatter under-specified | Added `kind` and `decision_version` to DEC frontmatter.                            |
| Registry role drift             | DocOS now classifies ADR/DEC primary records as decisions by domain.               |
| Generated path drift            | Regenerated catalog and toctree after DEC archive moves.                           |
| Outdated quick ADR count        | Updated the quick reference to 41 ADRs: 40 accepted and 1 superseded.              |
| Supersession hidden in prose    | Added body metadata for current supersession edges.                                |

---

## Authority Boundary Review

| Surface | Current Ruling                                                |
| ------- | ------------------------------------------------------------- |
| ADR-038 | Repo ontology and projection control-plane architecture.      |
| ADR-039 | Subject-transition kernel and Docker-first local persistence. |
| ADR-040 | Current package topology and package metadata SSOT.           |
| ADR-041 | Target package ontology and extension modes.                  |
| DEC-009 | Worktree-first local collaboration and GitLab projection.     |
| DEC-010 | Whole-repo structural compression and reuse-first execution.  |
| DEC-011 | Single command plane and directive-driven convergence.        |

ADR-040 and ADR-041 own package architecture. DEC-009 through DEC-011 own collaboration,
compression, and command-plane process. OpenSpec specs own live behavior requirements. This keeps
decision records from absorbing runbook or spec authority.

---

## Supersession Graph

| Superseded | Replaced By | Status |
| ---------- | ----------- | ------ |
| ADR-019    | ADR-018     | Closed |
| DEC-002    | DEC-003     | Closed |
| DEC-005    | DEC-008     | Closed |
| DEC-006    | DEC-009     | Closed |
| DEC-007    | DEC-009     | Closed |

No active primary decision points to a missing supersession target.

---

## Mechanism Coverage

| Gate                         | Coverage                                                                 |
| ---------------------------- | ------------------------------------------------------------------------ |
| `adr-metadata`               | ADR filename, H1, metadata, dates, status, change ledger, maps           |
| `dec-metadata`               | DEC filename, H1, metadata, frontmatter, dates, change ledger, maps      |
| `adr-code-links`             | ADR/code forward coverage and derived reverse link consistency           |
| `dec-code-links`             | DEC/implementation forward coverage and derived reverse link consistency |
| `decision-integrity`         | Cross-family version, supersession, registry role, and status integrity  |
| registry and artifact checks | DocOS registry, catalog, and toctree drift                               |

---

## Residual Watch Items

These items are not blockers after this batch, but they define the next improvement frontier:

- Generate ADR/DEC README tables from metadata rather than hand-maintaining them.
- Promote supersession metadata into ADR frontmatter if ADR frontmatter becomes a canonical machine
  surface.
- Add impact explanations to every implementation-link row, not only path lists.
- Extend content audit from primary ADR/DEC files into historical ADR audit reports when those
  reports are next revised.

Closeout sequencing, review order, archive criteria, and post-closeout backlog are tracked in the
[Decision Record Governance Closeout Plan](decision-record-closeout-plan.md).

---

## Version History

| Version | Date       | Change                                         |
| ------- | ---------- | ---------------------------------------------- |
| 2.0     | 2026-05-13 | Record decision change ledger schema migration |
| 1.0     | 2026-05-12 | Record ADR/DEC system repair audit             |
