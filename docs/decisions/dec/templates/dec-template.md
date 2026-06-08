---
id: DEC-000-short-slug
kind: DEC
status: Draft
owner: '[team or individual]'
date: YYYY-MM-DD
decision_version: 1.0
decision_changed: YYYY-MM-DD
record_reviewed: YYYY-MM-DD
summary: '[one-line summary]'
supersedes:
superseded_by:
links:
---

# DEC-000: [English Title]

- **Decision Makers**: [Team] | [Role]
- **Status**: Draft | Accepted | Superseded
- **Decision Date**: YYYY-MM-DD
- **Decision Version**: 1.0
- **Decision Change Date**: YYYY-MM-DD
- **Record Review Date**: YYYY-MM-DD
- **Scope**: [SDD workflow | Modeling tools | Quality tooling | Control plane | ...]
- **Reference map**: [DEC Index](../dec-index.md)

Reference maps:

- [ADR Index](../../adr/README.md)
- [OpenSpec Change Workflow](../../../../openspec/changes/README.md)
- [Decision Record Operating Model][guide-decision-record-operating-model]

Prefer `di-effect docs decision create DEC --title "..." --decision-date YYYY-MM-DD` for new records
so the initial frontmatter, ledger, and generated artifacts start from one transaction. Use
`di-effect docs decision transaction DEC-### --from-version ...` for semantic updates so the default
path remains dry-run until `--apply` is explicit. The lower-level `di-effect docs decision update`
command remains available for scripted update workflows that already provide an explicit `--dry-run`
or reviewed write path.

---

## Context

What is the issue that motivates this decision or change?

---

## Decision

What is the change that is being proposed and/or decided?

---

## Consequences

What becomes easier or more difficult because of this change?

### Positive

- ...

### Negative

- ...

### Neutral

- ...

---

## Alternatives Considered

| Alternative | Pros | Cons | Why Rejected |
| ----------- | ---- | ---- | ------------ |
| Option A    | ...  | ...  | ...          |
| Option B    | ...  | ...  | ...          |

---

## Implementation Notes

Key implementation details or migration steps.

---

## Related

- ADRs: [ADR Index](../../adr/README.md); related file example: `../../adr/accepted/adr-nnn-slug.md`
- DECs: [DEC Index](../dec-index.md); sibling file example: `../accepted/dec-nnn-slug.md`
- OpenSpec changes: [OpenSpec change workflow](../../../../openspec/changes/README.md) (if
  applicable)

---

## Author Checklist

- [ ] Update [`../README.md`](../README.md).
- [ ] Update [`../dec-dependency-map.md`](../dec-dependency-map.md).
- [ ] Update the forward row in [`../dec-code-links.md`](../dec-code-links.md) when the DEC binds
  implementation paths.
- [ ] Regenerate derived reverse rows with
  `di-effect docs check quality dec-code-links --update-derived`.
- [ ] Refresh generated ADR/DEC indexes and dependency maps with `di-effect docs decision refresh`.
- [ ] For semantic updates after acceptance, run
  `di-effect docs decision transaction --from-version ...`, review the planned transition, then
  rerun with `--apply`.
- [ ] Run `di-effect docs check quality decision-version-guard`.
- [ ] Regenerate generated decision artifacts with
  `di-effect docs check quality decision-artifacts --update-derived`.
- [ ] Run `di-effect docs check quality dec-metadata`.
- [ ] Run `di-effect docs check quality dec-code-links`.
- [ ] Run `di-effect docs check quality decision-integrity`.
- [ ] Run `di-effect docs check quality decision-conflicts`.
- [ ] Run `di-effect docs check quality decision-family-symmetry`.
- [ ] Run `di-effect docs check quality decision-boundary`.

---

## Decision Change Ledger

This ledger records semantic changes to the ruling, not editorial maintenance. Use reverse
chronological order. Editorial-only changes update `Record Review Date` without adding a ledger row.

For semantic updates after acceptance, use `di-effect docs decision transaction --from-version ...`
first, then rerun with `--apply`. Evidence must point to a resolvable body section, spec, proof,
registry, or review artifact. Authority Delta must state the concrete authority change.

| Version | Date       | Change Class | Authority Delta | Impact                                                                | Evidence                                    |
| ------- | ---------- | ------------ | --------------- | --------------------------------------------------------------------- | ------------------------------------------- |
| 1.0     | YYYY-MM-DD | Accepted     | Initial ruling  | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision) |

[guide-decision-record-operating-model]: ../../../guides/reference/decision-record-operating-model.md
