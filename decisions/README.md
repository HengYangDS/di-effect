# Decisions

OpenSPEC decisions capture durable, repo-level choices that are not yet SSOT ADRs. SSOT and ADRs
remain authoritative; this folder records local decisions and references them.

## When To Write A Decision

- Long-lived tradeoffs, tooling choices, or architectural pivots that do not yet require an ADR.
- Any choice that affects multiple packages but stays within existing ADR/SSOT constraints.
- Any OpenSPEC workflow definition or governance change.

---

## Naming

- Use `0001-short-title.md` and increment.

---

## Structure

- Use `decisions/template.md` as the baseline.
- Include references to relevant SSOT/ADR entries instead of duplicating content.
- Required metadata front matter: `id`, `status`, `owner`, `date`, `summary`, `links`, `ssot_refs`.
- Track lifecycle fields: `supersedes`, `superseded_by`.
- Required sections: `Summary`, `Context`, `Decision`, `Alternatives Considered`, `Consequences`,
  `Rollback Plan`, `Evidence`.

---

## Workflow

1. Draft a spec in `specs/` if behavior or API changes are involved.
1. Record the durable choice here when it is accepted.
1. Add a change note in `changes/` for the implementation delta.
1. Promote to SSOT/ADR when the decision crosses architecture boundaries.

---

## Index

- `decisions/0001-open-spec-governance.md` - OpenSPEC governance for repo-local
  specs/decisions/changes.
- `decisions/0002-architecture-tooling-structurizr.md` - Superseded by
  `decisions/0003-architecture-tooling-likec4.md`.
- `decisions/0003-architecture-tooling-likec4.md` - Adopt LikeC4 CLI for architecture modeling
  (Mermaid export).
- `decisions/0004-architecture-checks-python.md` - Import Linter and Pyreverse architecture checks.
- `decisions/0005-spec-tooling-speckit.md` - Adopt SpecKit for repo-local spec workflows; keep
  SpecFact optional for enforcement.
- `decisions/0006-enterprise-agentic-control-plane.md` - Adopt GitLab-first task control via
  provider boundary, OpenSpec-first governance, and Docker-first runtime.
- `decisions/0007-provider-boundary-and-single-master-enforcement.md` - Enforce P1 provider-boundary
  productionization and P2 GitLab-first single-master control-plane lock.
