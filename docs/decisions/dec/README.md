---
Status: stable
Date: 2026-04-14
---

# Tooling and Process Decisions (DEC)

- **Last Updated**: 2026-05-14
- **Status**: Active
- **Reference map**: [DEC Index](dec-index.md)

DEC records govern durable operational, tooling, collaboration, and projection choices after Tao,
subject ownership, and architecture have already been resolved.

DEC records are **not** Architecture Decision Records (ADR). ADRs cover kernel, runtime,
package-ontology, and other durable architecture constraints and live in
[`docs/decisions/adr/`](../adr/README.md). DECs do not own live behavior either; subject behavior
and change intent live in [`openspec/specs/README.md`](../../../openspec/specs/README.md) and
[`openspec/changes/README.md`](../../../openspec/changes/README.md).

Superseded records are kept under [`archive/`](archive) and are not part of the default reading
order. New DECs must start from the [DEC template](templates/dec-template.md), update
[DEC implementation links](dec-code-links.md), and refresh the generated [DEC index](dec-index.md)
plus [DEC dependency map](dec-dependency-map.md). Shared ADR/DEC lifecycle, versioning,
supersession, and quality-gate rules are defined by the
[Decision Record Operating Model][guide-decision-record-operating-model].

---

## Canonical Index

This README is the DEC landing guide only. The generated primary-record table lives in
[`dec-index.md`](dec-index.md), dependency facts live in
[`dec-dependency-map.md`](dec-dependency-map.md), and cross-family traceability lives in the
generated [Decision Knowledge Graph](../../_generated/decision-graph.md).

<!-- decision-family-summary:begin -->

| Artifact                 | Path                                                                        | Role                                                                               |
| ------------------------ | --------------------------------------------------------------------------- | ---------------------------------------------------------------------------------- |
| DEC Index                | [dec-index.md](dec-index.md)                                                | Tooling and process authority; accepted=7, superseded=4, latest_change=2026-05-14. |
| DEC Dependency Map       | [dec-dependency-map.md](dec-dependency-map.md)                              | Generated decision-reference rows for every primary DEC record.                    |
| DEC Implementation Links | [dec-code-links.md](dec-code-links.md)                                      | Authored forward implementation links plus generated reverse lookup.               |
| Decision Knowledge Graph | [decision-graph.md](../../_generated/decision-graph.md)                     | Generated cross-family edge audit for ADR and DEC records.                         |
| Decision Changelog       | [decision-changelog.md](../../_generated/decision-changelog.md)             | Generated cross-family ledger event stream with impact text.                       |
| Decision Coverage Matrix | [decision-coverage-matrix.md](../../_generated/decision-coverage-matrix.md) | Generated typed evidence, impact-category, and graph coverage matrix.              |
| Decision Record Manifest | [decision_record_manifest.json](../../_meta/decision_record_manifest.json)  | Generated machine-readable ADR/DEC family and record projection.                   |

<!-- decision-family-summary:end -->

---

## Boundary

Use the smallest authoritative surface that matches the change:

1. use `spec` when changing live behavior, contracts, acceptance semantics, or change closure;
1. escalate to `ADR` when changing kernel invariants, architecture boundaries, package ontology, or
   runtime truth;
1. use `DEC` when Tao and ADR already stand, but tooling, collaboration, projection, or operational
   policy still needs a durable ruling;
1. use a guide or runbook when no new durable decision is required.

The active collaboration DEC is
[DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md). It keeps
`git worktree` as the canonical local parallel substrate and GitLab as the remote projection surface
without turning either into a second truth center.

The active command-plane convergence DEC is
[DEC-011](accepted/dec-011-single-command-plane-and-directive-driven-convergence.md). It collapses
public command authority onto `di-effect` and requires directive-driven contraction of governed
work.

---

## DEC Authoring Commands

Use the shared decision authoring surface for lifecycle operations:

- `di-effect docs decision create DEC --title ... --decision-date ... --review-date ...
  --decision-makers ... --scope ...`
- `di-effect docs decision update DEC-### --from-version ... --version ...`
- `di-effect docs decision transaction DEC-### --from-version ... --change-class ... --apply`
- `di-effect docs decision supersede DEC-### DEC-### --from-version ... --version ...`
- `di-effect docs decision archive DEC-###`
- `di-effect docs decision refresh`
- `di-effect docs decision check`
- `di-effect docs decision report`
- `di-effect docs decision trace --record DEC-###`
- `di-effect docs decision staleness --review-window-days 90`
- `di-effect docs decision drift --base-ref origin/dev --head-ref HEAD`
- `di-effect docs decision spot-check`
- `di-effect docs decision evidence-bundle`

---

## Maintenance

- Refresh [DEC Index](dec-index.md) and [DEC dependency map](dec-dependency-map.md) with
  `di-effect docs decision refresh` whenever a DEC is added, accepted, superseded, archived, or
  changes DEC references.
- Update the forward rows in [DEC implementation links](dec-code-links.md) when an accepted DEC
  binds tooling, configuration, command, spec, or operational implementation paths; each forward row
  must include concrete impact text, and the derived reverse rows must be regenerated with
  `di-effect docs check quality dec-code-links --update-derived`.
- Follow the
  [Decision Record Operating Model](../../guides/reference/decision-record-operating-model.md) for
  lifecycle, versioning, and supersession changes.
- Keep DEC frontmatter on the same canonical decision schema, field order, and H1 spacing as ADR
  frontmatter.
- For semantic DEC revisions, run `di-effect docs decision transaction --from-version ...` first,
  review the planned transition, then rerun with `--apply`.
- For new DECs, prefer `di-effect docs decision create DEC --title ... --decision-date ...` so
  record ID, frontmatter, initial ledger, and derived artifacts start from the same transaction.
- Use concrete ledger evidence: body section, OpenSpec change/spec, proof, registry, or review
  artifact; do not use placeholder text such as `Decision body`, `test`, or `unit test`; do not use
  a single broad anchor such as `[Decision](#decision)`; every evidence anchor or path must resolve
  inside the repository.
- Run `di-effect docs check quality decision-version-guard` before closeout when DEC files changed,
  and run `di-effect docs check quality decision-artifacts --update-derived` after accepted/archive
  record changes.
- Run `di-effect docs check quality dec-metadata` and `di-effect docs check quality dec-code-links`.
- Run `di-effect docs check quality decision-integrity`.
- Run `di-effect docs check quality decision-conflicts`.
- Run `di-effect docs check quality decision-family-symmetry`.
- Run `di-effect docs check quality decision-boundary`.
- Run `di-effect docs decision report`, `di-effect docs decision staleness`, and
  `di-effect docs decision drift` before local closeout, and sample targeted graph evidence with
  `di-effect docs decision trace --record DEC-###`.

---

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 1.13    | 2026-05-14 | Add closeout report and graph trace command guidance              |
| 1.12    | 2026-05-14 | Enforce metadata order and graph review lens governance           |
| 1.11    | 2026-05-14 | Add transaction-backed create plus full lifecycle authoring       |
| 1.10    | 2026-05-14 | Add family-symmetry and generated-artifact refresh commands       |
| 1.9     | 2026-05-14 | Require resolvable DEC ledger evidence and authority deltas       |
| 1.8     | 2026-05-13 | Move canonical DEC record index out of README                     |
| 1.7     | 2026-05-13 | Reject broad-only DEC ledger evidence anchors                     |
| 1.6     | 2026-05-13 | Require concrete DEC ledger evidence in history gates             |
| 1.5     | 2026-05-13 | Require ordered machine frontmatter and concrete DEC impact links |
| 1.4     | 2026-05-13 | Require canonical shared decision frontmatter                     |
| 1.3     | 2026-05-13 | Point semantic DEC updates at guarded authoring flow              |
| 1.2     | 2026-05-12 | Link shared decision-record operating model                       |
| 1.1     | 2026-05-12 | Add complete DEC index, archive split, and map gates              |
| 1.0     | 2026-04-21 | Initial DEC reading guide                                         |

[guide-decision-record-operating-model]: ../../guides/reference/decision-record-operating-model.md
