# Design: audit-openspec-sdd-control-plane

---

## Context

The SDD control plane is already distributed across live specs, active changes, archive history,
capability-local profiles, the dynamic facet policy, generated taxonomy, routing evidence, and
repo-local validation commands. That distribution is valid only when each surface has one boundary
role and no projection or gate becomes a second owner.

---

## Goals / Non-Goals

**Goals:**

- Classify OpenSpec SDD surfaces into stable boundary roles.
- Preserve live capability ownership and facet policy as existing SSOTs.
- Make follow-up convergence slices executable without relying on agent memory.

**Non-Goals:**

- Add a new OpenSpec capability.
- Add a new CLI command in this slice.
- Mutate capability profiles, dynamic facet policy, or routing evidence.
- Clean unrelated dirty task worktrees.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change folders, proposal/design/tasks artifacts, delta specs, live specs, official
    validation, and official archive lifecycle.

- Repo-local extensions retained:

  - Dynamic facet registry and coverage policy.
  - Capability-local profiles.
  - Taxonomy overview projection.
  - Routing-signal and profile-repair evidence.
  - Repo-local validation gates.

- Rejected parallel workflow:

  - A central SDD control-plane registry is rejected because it would duplicate live spec ownership,
    profile metadata, dynamic facet policy, and validator authority.

---

## Audit Ledger

Mutable truth surfaces:

- `openspec/specs/<capability>/spec.md`: live capability behavior and requirement truth.
- `openspec/specs/<capability>/capability.toml`: capability-local support metadata.
- `.config/tooling/repo/openspec_dynamic_facets.toml`: dynamic facet vocabulary, coverage policy,
  and policy identity metadata.
- `openspec/changes/<slug>/`: active change lifecycle truth before archive.
- `openspec/changes/archive/<date-slug>/`: historical change evidence after archive.

Derived projections:

- `openspec/specs/README.md`: taxonomy overview generated from live specs and profiles.
- `di-effect repo openspec routing-signals`: route, facet-pressure, residual, and topology evidence.
- `di-effect repo openspec profile-repair plan`: advisory repair queue over profiles and facets.

Validation gates:

- `di-effect repo openspec check change-completeness`
- `di-effect repo openspec check spec-deltas`
- `di-effect repo openspec check live-spec-diff`
- `di-effect repo openspec check capability-profiles`
- `di-effect repo openspec taxonomy check`
- `di-effect repo openspec check artifact-paths`
- `di-effect repo openspec archive-layout --check`
- `di-effect repo openspec official validate --changes`
- `di-effect repo openspec official validate --specs`
- `openspec validate --all`

Residual review signals:

- Archived invalid facet metadata.
- No-history live capabilities.
- Stale generated projections.
- Fileless active change shells.
- Dirty or retained task-worktree state.

---

## Decisions

- Keep the audit ledger in `design.md` for this slice; it is evidence, not a new registry.
- Add long-lived normative requirements to `taxonomy-governance` and `openspec-validation` only.
- Defer any executable audit command until a follow-up change can reuse existing validation models.

---

## Risks / Trade-offs

- Spec-only requirements can drift if no executable check is added; the mitigation is to make the
  follow-up slice `unify-openspec-validation-model` implement evidence from existing gates.
- The ledger is deliberately compact and does not enumerate every historical archive condition.

---

## Migration Plan

- No migration is required.
- Archive with `--skip-specs` after live specs are synchronized manually.

---

## Open Questions

- None.
