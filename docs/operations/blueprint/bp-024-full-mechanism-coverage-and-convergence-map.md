---
Status: stable
Date: 2026-04-14
---

# Kernel Coverage And Convergence Map

- **Status**: Active
- **Last Updated**: 2026-04-11

## Purpose

Prove that the active subject-transition kernel covers every important mechanism family in the
repository without creating a second operating center.

This blueprint answers one question: if a mechanism exists, where does it belong in
`Tao + Subject + Transition + Chronicle`, and should it be kept, absorbed, projected, or retired?

---

## Relationship To Other Blueprints

1. [BP-001 Repository Mechanism Landscape](bp-001-repository-mechanism-landscape.md) records the
   current as-is surface area.
1. [BP-002 Local-First Pluggable Architecture][runbook-bp-002-local-first-pluggable-architecture]
   records the architectural direction for local-first governance and reusable capability layers.
1. [BP-022 Repo Ontology and RepoOS Control
   Plane][runbook-bp-022-repo-ontology-and-repoos-control-plane]
   captures repository-wide ontology inputs.
1. [BP-023 Subject-Transition Kernel Blueprint][runbook-bp-023-subject-transition-kernel-blueprint]
   defines the semantic kernel.
1. [BP-025 Kernel Convergence and Residue
   Erasure][runbook-bp-025-kernel-convergence-and-residue-erasure]
   defines destructive migration waves.

---

## Coverage Constraints

### Full Coverage

Every active mechanism family maps to exactly one primary kernel plane.

### No New Semantic Island

A new subsystem may provide implementation leverage, but it must not become an additional center of
truth, routing, or policy.

### Local Owner Preservation

Truth stays close to its subject owner. The kernel composes owners; it does not duplicate them into
one giant central database.

### Projection Discipline

Remote trackers, dashboards, generated documents, indexes, and reports are projections unless the
kernel explicitly assigns them ownership.

### Residue Must Be Named

Compatibility surfaces are allowed only when they are named as residue, bounded by migration, and
prevented from re-promoting themselves into active authority.

---

## Convergence Matrix

| Mechanism family                            | Kernel plane                   | Canonical owner or anchor                                                       | Disposition                     |
| ------------------------------------------- | ------------------------------ | ------------------------------------------------------------------------------- | ------------------------------- |
| `system/tao.md`                             | `tao`                          | `system/tao.md`                                                                 | keep                            |
| `system/routing.toml`                       | `transition`                   | `system/routing.toml`                                                           | keep                            |
| OpenSpec capabilities and changes           | `owner` + `transition`         | `openspec/specs/`, `openspec/changes/`                                          | keep                            |
| ADR, DEC, active blueprints                 | `owner`                        | `docs/decisions/adr/`, `docs/decisions/dec/`, active blueprint chain            | keep                            |
| DocOS registries and stable paths           | `owner`                        | `docs/_meta/**`                                                                 | keep                            |
| RepoOS policy registries                    | `owner`                        | `.config/tooling/repo/**`                                                       | keep                            |
| MCP assembly and target export rules        | `owner`                        | `.config/tooling/mcp/**`                                                        | keep                            |
| task worktrees, leases, local control plane | `transition`                   | repo-local collaboration runtime                                                | keep                            |
| GitLab review, CI, branch publication       | `projection`                   | GitLab                                                                          | keep as remote projection       |
| Temporal workflows and workers              | `transition`                   | `tools/autonomy/**` and runtime managers                                        | keep                            |
| repo-owned local PostgreSQL stacks          | `transition` runtime substrate | Docker Compose + `var/tools/<stack>/`                                           | keep as Docker-first            |
| package code and shared primitives          | `owner` realization            | `packages/**`                                                                   | keep and compact                |
| command checks, tests, run orchestrators    | `transition` proof fabric      | `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/**`, `tests/**` | keep                            |
| opportunity discovery and tuning loops      | `transition` + `chronicle`     | Chronicle-first evidence signals + task sync reports                            | keep and converge               |
| generated docs, scorecards, dashboards      | `projection`                   | generated outputs                                                               | keep as derived only            |
| archived bootstrap-registry artifacts       | `compatibility`                | historical carry-over only                                                      | keep in archive only            |
| `var/tools/control_plane/**`                | `projection`                   | local coordination leases, board, and locks                                     | keep as runtime projection only |
| historical second-authority residue         | `compatibility` projection     | noncanonical second authority                                                   | delete                          |
| fixed-seat language and seat numerology     | `compatibility` ontology       | historical collaboration residue                                                | demote then retire              |

---

## Repo-Wide Mapping

### Governance And Design

- `system/**` defines Tao source text, routing, and machine-readable guardrails.
- `openspec/**` remains normative behavior and change truth.
- `docs/decisions/adr/**`, `docs/decisions/dec/**`, and the active blueprint chain remain decision
  truth.
- `.config/tooling/repo/**` remains the repo policy and ontology input family.

### Collaboration

- Canonical local collaboration runs through worktrees, leases, context refs, and the repo-local
  control plane.
- Control-plane append/load, weekly metrics, and task-branch recovery must consume one shared
  Chronicle transition runtime instead of projecting or resolving Chronicle independently.
- Remote collaboration projects to GitLab for review, CI, merge, and disaster rebuild.
- Compatibility trackers are adapters only.

### Runtime

- Docker owns canonical repo-local runtime services.
- Temporal owns durable transition execution.
- Canonical local PostgreSQL stays inside Docker when it backs a repo runtime stack.

### Evolution

- Opportunity discovery, tuning, and compaction consume Chronicle-first evidence signals.
- Repeated residue must become extraction, schema, constructor, lint rule, or waiver with expiry.

---

## What This Blueprint Rejects

1. a second universal metadata dump as semantic owner,
1. fixed seats as architecture truth,
1. provider-specific task trackers as the kernel center,
1. host-native databases for canonical repo-local runtime stacks, and
1. repeated hand-maintained prose or helpers that should be extracted into one owner surface.

---

## Immediate Execution Implications

1. Planning surfaces must declare subject ownership and reuse intent before implementation starts.
1. New package or script work must prefer extraction into existing shared primitives.
1. Duplicate documentation themes must be collapsed behind one topic owner plus projections.
1. `Chronicle` becomes the default fact stream for evolution loops, and transition producers or
   consumers must use the shared runtime contract before adding any new projection helper.
1. Docker-first must be interpreted literally for repo-owned local persistence, not only for app
   containers.

---

## Acceptance Criteria

1. Every active mechanism family can be located in one row of this map.
1. No active mechanism still requires historical second-authority residue, fixed seats, or the
   archived bootstrap-registry snapshot to remain the semantic center.
1. New automation can determine whether it is mutating an owner, executing a transition, or merely
   creating a projection.
1. The repository can keep reducing duplicate code, duplicate docs, and late-stage drift without
   adding more governance islands.

[runbook-bp-002-local-first-pluggable-architecture]: bp-002-local-first-pluggable-architecture.md
[runbook-bp-022-repo-ontology-and-repoos-control-plane]: bp-022-repo-ontology-and-repoos-control-plane.md
[runbook-bp-023-subject-transition-kernel-blueprint]: bp-023-subject-transition-kernel-blueprint.md
[runbook-bp-025-kernel-convergence-and-residue-erasure]: bp-025-kernel-convergence-and-residue-erasure.md
