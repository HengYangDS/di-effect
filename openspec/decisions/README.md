# Decisions

OpenSPEC decisions capture durable, repo-level choices that are not yet SSOT ADRs. SSOT and ADRs
remain authoritative; this folder records local decisions and references them.

## When To Write A Decision

- Long-lived tradeoffs, tooling choices, or architectural pivots that do not yet require an ADR.
- Any choice that affects multiple packages but stays within existing ADR/SSOT constraints.
- Any OpenSPEC workflow definition or governance change.

---

## Naming

- Use `openspec/decisions/active/0001-short-title.md` and increment.

---

## Structure

- Use `openspec/decisions/template.md` as the baseline.
- `openspec/decisions/` is a control surface: keep only `README.md`, `template.md`, `active/`, and `archive/`.
- Store active numbered decisions in `openspec/decisions/active/`.
- Move closed or superseded decisions to `openspec/decisions/archive/` and keep stable links.
- Include references to relevant SSOT/ADR entries instead of duplicating content.
- Required metadata front matter: `id`, `status`, `owner`, `date`, `summary`, `links`, `ssot_refs`.
- Track lifecycle fields: `supersedes`, `superseded_by`.
- Required sections: `Summary`, `Context`, `Decision`, `Alternatives Considered`, `Consequences`,
  `Rollback Plan`, `Evidence`.

---

## Workflow

1. Draft a spec in `openspec/specs/active/` if behavior or API changes are involved.
1. Record the durable choice here when it is accepted.
1. Add a change note in `openspec/changes/active/` for the implementation delta.
1. Promote to SSOT/ADR when the decision crosses architecture boundaries.

---

## Index

- `openspec/decisions/active/0001-open-spec-governance.md` - OpenSPEC governance for repo-local
  `openspec/specs/`, `openspec/changes/`, `openspec/decisions/`.
- `openspec/decisions/active/0002-architecture-tooling-structurizr.md` - Superseded by
  `openspec/decisions/active/0003-architecture-tooling-likec4.md`.
- `openspec/decisions/active/0003-architecture-tooling-likec4.md` - Adopt LikeC4 CLI for architecture modeling
  (Mermaid export).
- `openspec/decisions/active/0004-architecture-checks-python.md` - Import Linter and Pyreverse architecture checks.
- `openspec/decisions/archive/0005-superseded-sdd-tooling-selection.md` - Historical superseded
  tooling selection record retained for audit traceability.
- `openspec/decisions/active/0006-enterprise-agentic-control-plane.md` - Adopt GitLab-first task control via
  provider boundary, OpenSpec-first governance, and Docker-first runtime.
- `openspec/decisions/active/0007-provider-boundary-and-single-master-enforcement.md` - Enforce provider-boundary
  productionization and GitLab-first single-master control-plane lock.
- `openspec/decisions/active/0008-openspec-only-sdd-toolchain.md` - Adopt OpenSpec as the sole
  active SDD authoring tool. Supersedes DEC-0005.
