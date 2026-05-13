---
Status: stable
Date: 2026-04-14
---

# Tooling and Process Decisions (DEC)

- **Last Updated**: 2026-05-13
- **Status**: Active
- **Reference map**: [Docs Index](../README.md)

DEC records govern durable operational, tooling, collaboration, and projection choices after Tao,
subject ownership, and architecture have already been resolved.

DEC records are **not** Architecture Decision Records (ADR). ADRs cover kernel, runtime,
package-ontology, and other durable architecture constraints and live in
[`docs/adr/`](../adr/README.md). DECs do not own live behavior either; subject behavior and change
intent live in [`openspec/specs/README.md`](../../openspec/specs/README.md) and
[`openspec/changes/README.md`](../../openspec/changes/README.md).

Superseded records are kept under [`archive/`](archive/) and are not part of the default reading
order. New DECs must start from the [DEC template](templates/dec-template.md), update
[DEC dependency map](dec-dependency-map.md), and update
[DEC implementation links](dec-code-links.md). Shared ADR/DEC lifecycle, versioning, supersession,
and quality-gate rules are defined by the
[Decision Record Operating Model](../guides/reference/decision-record-operating-model.md).

---

## Index

<!-- decision-record-index:begin -->

### Accepted

| DEC                                                                                        | Title                                                       | Version | Changed    | Reviewed   |
| ------------------------------------------------------------------------------------------ | ----------------------------------------------------------- | ------- | ---------- | ---------- |
| [DEC-001](accepted/dec-001-open-spec-governance.md)                                        | OpenSpec Governance                                         | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-003](accepted/dec-003-architecture-tooling-likec4.md)                                 | Architecture Tooling Baseline (LikeC4)                      | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-004](accepted/dec-004-architecture-checks-python.md)                                  | Python Architecture Checks                                  | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-008](accepted/dec-008-openspec-only-sdd-toolchain.md)                                 | OpenSpec-Only SDD Toolchain                                 | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-009](accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)    | Worktree-First Local Collaboration and GitLab Projection    | 1.3     | 2026-05-13 | 2026-05-13 |
| [DEC-010](accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md) | Whole-Repo Structural Compression and Reuse-First Execution | 1.0     | 2026-04-18 | 2026-05-13 |
| [DEC-011](accepted/dec-011-single-command-plane-and-directive-driven-convergence.md)       | Single Command Plane and Directive-Driven Convergence       | 1.2     | 2026-05-13 | 2026-05-13 |

### Superseded

| DEC                                                                           | Title                                           | Version | Changed    | Reviewed   |
| ----------------------------------------------------------------------------- | ----------------------------------------------- | ------- | ---------- | ---------- |
| [DEC-002](archive/dec-002-architecture-tooling-structurizr.md)                | Architecture Tooling Baseline (Structurizr)     | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-005](archive/dec-005-superseded-sdd-tooling-selection.md)                | Historical SDD Tooling Selection                | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-006](archive/dec-006-enterprise-agentic-control-plane.md)                | Enterprise Agentic Control Plane                | 1.1     | 2026-05-12 | 2026-05-13 |
| [DEC-007](archive/dec-007-provider-boundary-and-single-master-enforcement.md) | Provider Boundary and Single-Master Enforcement | 1.1     | 2026-05-12 | 2026-05-13 |

<!-- decision-record-index:end -->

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

## Maintenance

- Update this index whenever a DEC is added, accepted, superseded, or archived.
- Update [DEC dependency map](dec-dependency-map.md) when a DEC references another DEC.
- Update the forward rows in [DEC implementation links](dec-code-links.md) when an accepted DEC
  binds tooling, configuration, command, spec, or operational implementation paths; each forward row
  must include concrete impact text, and the derived reverse rows must be regenerated with
  `di-effect docs check quality dec-code-links --update-derived`.
- Follow the
  [Decision Record Operating Model](../guides/reference/decision-record-operating-model.md) for
  lifecycle, versioning, and supersession changes.
- Keep DEC frontmatter on the same canonical decision schema, field order, and H1 spacing as ADR
  frontmatter.
- For semantic DEC revisions, run `di-effect docs decision update --from-version ... --dry-run`,
  review the planned transition, then rerun without `--dry-run`.
- Use concrete ledger evidence: body section, OpenSpec change/spec, proof, registry, or review
  artifact; do not use placeholder text such as `Decision body`, `test`, or `unit test`; do not use
  a single broad anchor such as `[Decision](#decision)`.
- Run `di-effect docs check quality dec-metadata` and `di-effect docs check quality dec-code-links`.

---

## Version History

| Version | Date       | Change                                                            |
| ------- | ---------- | ----------------------------------------------------------------- |
| 1.7     | 2026-05-13 | Reject broad-only DEC ledger evidence anchors                     |
| 1.6     | 2026-05-13 | Require concrete DEC ledger evidence in history gates             |
| 1.5     | 2026-05-13 | Require ordered machine frontmatter and concrete DEC impact links |
| 1.4     | 2026-05-13 | Require canonical shared decision frontmatter                     |
| 1.3     | 2026-05-13 | Point semantic DEC updates at guarded authoring flow              |
| 1.2     | 2026-05-12 | Link shared decision-record operating model                       |
| 1.1     | 2026-05-12 | Add complete DEC index, archive split, and map gates              |
| 1.0     | 2026-04-21 | Initial DEC reading guide                                         |
