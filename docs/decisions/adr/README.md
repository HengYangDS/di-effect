---
Status: stable
Date: 2026-04-14
---

# Architecture Decision Records (ADR)

- **Last Updated**: 2026-05-14
- **Scope**: ADR index and reading guide
- **Status**: Active
- **Reference map**: [ADR Index](adr-index.md)

Core framework design decisions under [`accepted/`](accepted) (`accepted/adr-###-slug.md`). These
cover immutability, layer boundaries, DI system, type system, concurrency, and other foundational
architecture choices. Large ADRs may include a same-named section folder for appendices; the primary
file stays the entry point.

Tooling and process decisions live in a separate directory:
[`docs/decisions/dec/`](../dec/README.md).

Superseded records are kept under [`archive/`](archive) and are not part of the default reading
order. ADR/DEC lifecycle, versioning, supersession, and gate semantics are defined by the
[Decision Record Operating Model][guide-decision-record-operating-model].

---

## Canonical Index

This README is the ADR landing guide only. The generated primary-record table lives in
[`adr-index.md`](adr-index.md), dependency facts live in
[`adr-dependency-map.md`](adr-dependency-map.md), and cross-family traceability lives in the
generated [Decision Knowledge Graph](../../_generated/decision-graph.md).

<!-- decision-family-summary:begin -->

| Artifact                 | Path                                                                        | Role                                                                         |
| ------------------------ | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| ADR Index                | [adr-index.md](adr-index.md)                                                | Architecture authority; accepted=40, superseded=1, latest_change=2026-05-22. |
| ADR Dependency Map       | [adr-dependency-map.md](adr-dependency-map.md)                              | Generated decision-reference rows for every primary ADR record.              |
| ADR Implementation Links | [adr-code-links.md](adr-code-links.md)                                      | Authored forward implementation links plus generated reverse lookup.         |
| Decision Knowledge Graph | [decision-graph.md](../../_generated/decision-graph.md)                     | Generated cross-family edge audit for ADR and DEC records.                   |
| Decision Changelog       | [decision-changelog.md](../../_generated/decision-changelog.md)             | Generated cross-family ledger event stream with impact text.                 |
| Decision Coverage Matrix | [decision-coverage-matrix.md](../../_generated/decision-coverage-matrix.md) | Generated typed evidence, impact-category, and graph coverage matrix.        |
| Decision Record Manifest | [decision_record_manifest.json](../../_meta/decision_record_manifest.json)  | Generated machine-readable ADR/DEC family and record projection.             |

<!-- decision-family-summary:end -->

---

## ADR Format

ADRs must follow the unified structure (see
[ADR Template: [English Title]](templates/adr-template.md)):

```markdown
---
id: ADR-000-short-slug
kind: ADR
status: Draft
owner: architecture-committee
date: YYYY-MM-DD
decision_version: X.Y
decision_changed: YYYY-MM-DD
record_reviewed: YYYY-MM-DD
summary: '[one-line summary]'
supersedes:
superseded_by:
links:
---

# ADR-000: Concise Decision Title

- **Decision Makers**: ...
- **Priority**: ...
- **Status**: Draft / Accepted / Superseded
- **Decision Date**: YYYY-MM-DD
- **Decision Version**: X.Y
- **Decision Change Date**: YYYY-MM-DD
- **Record Review Date**: YYYY-MM-DD
- **Scope**: [System] / [Core | Module | Global] / [Subsystem]
- **Constraints**: See [Constraints](#constraints)

---

## Background
---
## Problem Statement
---
## Constraints
---
## Decision
---
## Impact Assessment
---
## Alternatives
---
## References
---
## Decision Change Ledger
```

Primary ADR frontmatter uses the same machine-readable decision schema as DEC frontmatter. Body
metadata remains the human-readable mirror, and date/version frontmatter fields must match it. The
canonical field order is part of the machine contract, and the frontmatter block must be followed by
one blank line before the H1.

---

## ADR Authoring Commands

Use the shared decision authoring surface for lifecycle operations:

- `di-effect docs decision create ADR --title ... --decision-date ... --review-date ...
  --decision-makers ... --scope ...`
- `di-effect docs decision update ADR-### --from-version ... --version ...`
- `di-effect docs decision transaction ADR-### --from-version ... --change-class ... --apply`
- `di-effect docs decision supersede ADR-### ADR-### --from-version ... --version ...`
- `di-effect docs decision archive ADR-###`
- `di-effect docs decision refresh`
- `di-effect docs decision check`
- `di-effect docs decision report`
- `di-effect docs decision trace --record ADR-###`
- `di-effect docs decision staleness --review-window-days 90`
- `di-effect docs decision drift --base-ref origin/dev --head-ref HEAD`
- `di-effect docs decision spot-check`
- `di-effect docs decision evidence-bundle`

---

## ADR Author Checklist

- [ ] Update the forward ADR-to-code rows in [`adr-code-links.md`](adr-code-links.md) with concrete
  impact text for each bound path group.
- [ ] Regenerate derived code-to-ADR rows with
  `di-effect docs check quality adr-code-links --update-derived`.
- [ ] Keep canonical frontmatter, body metadata, and Decision Change Ledger aligned.
- [ ] Refresh generated ADR/DEC indexes and dependency maps with `di-effect docs decision refresh`.
- [ ] For semantic ADR revisions, run `di-effect docs decision transaction --from-version ...`
  first, review the planned transition, then rerun with `--apply`.
- [ ] For new ADRs, prefer `di-effect docs decision create ADR --title ... --decision-date ...` so
  record ID, frontmatter, initial ledger, and derived artifacts start from the same transaction.
- [ ] Use concrete ledger evidence: body section, OpenSpec change/spec, proof, registry, or review
  artifact; do not use placeholder text such as `Decision body`, `test`, or `unit test`; do not use
  a single broad anchor such as `[Decision](#decision)`; every evidence anchor or path must resolve
  inside the repository.
- [ ] Run `di-effect docs check quality decision-version-guard` before closeout when ADR files
  changed, and run `di-effect docs check quality decision-artifacts --update-derived` after
  accepted/archive record changes.
- [ ] Run `di-effect docs check quality adr-code-links`.
- [ ] Run `di-effect docs check quality adr-metadata`.
- [ ] Run `di-effect docs check quality decision-integrity`.
- [ ] Run `di-effect docs check quality decision-conflicts`.
- [ ] Run `di-effect docs check quality decision-family-symmetry`.
- [ ] Run `di-effect docs check quality decision-boundary`.
- [ ] Run `di-effect docs decision report`, `di-effect docs decision staleness`, and
  `di-effect docs decision drift` before local closeout, and sample targeted graph evidence with
  `di-effect docs decision trace --record ADR-###`.

---

## Supporting ADR Artifacts

- [ADR Index](adr-index.md) - ADR reading order SSOT
- [ADR Dependency Map](adr-dependency-map.md) - ADR dependency map
- [ADR Code Link Registry](adr-code-links.md) - ADR/code bidirectional link registry
- [Decision Knowledge Graph](../../_generated/decision-graph.md) - generated cross-family graph
- [Decision Coverage Matrix](../../_generated/decision-coverage-matrix.md) - generated typed
  evidence, impact-category, and graph coverage matrix
- [Decision Record Manifest](../../_meta/decision_record_manifest.json) - generated machine
  projection of family and primary-record state
- [Decision Family Registry](../../_meta/decision_families.toml) - tracked ADR/DEC family contract
- [Decision Record Operating Model](../../guides/reference/decision-record-operating-model.md) -
  shared ADR/DEC lifecycle and versioning contract

---

## Related Documents

### Active documents

- [Planning Boundary](../../architecture/planning-boundary.md)
- [Design Style Guide](../../guides/design/design-style-guide.md)
- [Framework Overview](../../architecture/framework-overview.md)
- [Type System](../../architecture/type-system.md)
- [Implementation Reference](../../architecture/implementation-reference.md)

---

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 3.17    | 2026-05-14 | Add closeout report and graph trace command guidance              |
| 3.16    | 2026-05-14 | Enforce metadata order and graph review lens governance           |
| 3.15    | 2026-05-14 | Add transaction-backed create plus full lifecycle authoring       |
| 3.14    | 2026-05-14 | Add family-symmetry and generated-artifact refresh commands       |
| 3.13    | 2026-05-14 | Require resolvable ADR ledger evidence and authority deltas       |
| 3.12    | 2026-05-13 | Move canonical ADR record index out of README                     |
| 3.11    | 2026-05-13 | Reject broad-only ADR ledger evidence anchors                     |
| 3.10    | 2026-05-13 | Require concrete ADR ledger evidence in history gates             |
| 3.9     | 2026-05-13 | Require ordered machine frontmatter and concrete ADR impact links |
| 3.8     | 2026-05-13 | Require canonical ADR decision frontmatter                        |
| 3.7     | 2026-05-13 | Point semantic ADR updates at guarded authoring command           |
| 3.6     | 2026-05-12 | Link decision-record operating model and decision-version field   |
| 3.5     | 2026-05-12 | Add ADR-036 through ADR-041 coverage and reading paths            |
| 3.4     | 2026-02-28 | Require ADR/code link registry updates for new ADRs               |
| 3.3     | 2026-02-28 | Add ADR/code bidirectional link registry                          |
| 3.2     | 2026-01-27 | Promote ADR-034/035 to Accepted (implementation gates defined)    |
| 3.1     | 2026-01-26 | Add ADR-034/035 for pipeline and orchestration contracts          |
| 3.0     | 2026-01-26 | Add ADR-027/028/029, promote ADR-020/024, mark ADR-019 Superseded |
| 1.0     | 2026-01-22 | Initial version                                                   |

[guide-decision-record-operating-model]: ../../guides/reference/decision-record-operating-model.md
