# DI+Effect Documentation

This repository now reads kernel-first. The shortest complete path starts from the Tao system and
only then expands into architecture, package shells, operations, and studies.

- **Last Updated**: 2026-06-09
- **Reference map**: This document

---

## What This Documentation System Is

Documentation is the repository's knowledge sedimentation system. Its job is to let rough findings
be captured, refined, promoted into current authority, projected for discovery, and retired as
evidence without duplicating truth.

Every governed document should answer four questions:

| Axis     | Question                             | Passing answer                                                                 |
| -------- | ------------------------------------ | ------------------------------------------------------------------------------ |
| Subject  | What governed thing is this about?   | one owner surface can be named                                                 |
| Role     | What job does this document perform? | authority, procedure, explanation, projection, evidence, or exploration        |
| State    | Can it guide current action?         | current authority, derived view, historical evidence, generated view, or draft |
| Relation | How does it connect to owner truth?  | canonical for, derived from, supersedes, superseded by, or evidence for        |

Use the [Documentation Operating Model][guide-doc-operating-model] for the reusable first principles
and [SSOT Documentation Structure](guides/onboarding/doc-structure.md) for placement rules. This
page is the shortest human entry, not a second authority over those owner surfaces.

---

## Kernel-First Entry

Use the smallest path that answers the question. Expand only when the next surface points to a
different owner.

| Reader moment              | First surface                                              | Then expand to                                                                                           |
| -------------------------- | ---------------------------------------------------------- | -------------------------------------------------------------------------------------------------------- |
| New contributor            | [Getting Started](guides/onboarding/getting-started.md)    | [How to Read](guides/onboarding/how-to-read.md), [Contributing](../CONTRIBUTING.md)                      |
| Implementing a behavior    | [OpenSpec change workflow](../openspec/changes/README.md)  | owning package README, focused tests, [Runbook Registry](guides/reference/runbook-registry.md)           |
| Reviewing architecture     | [Architecture README](architecture/README.md)              | [ADR Index](decisions/adr/adr-index.md), [DEC Index](decisions/dec/dec-index.md), relevant OpenSpec spec |
| Operating or recovering    | [Runbook Registry](guides/reference/runbook-registry.md)   | [CI Contract](operations/ci-contract.md), [Agentic Workspace](operations/agentic-workspace.md)           |
| Maintaining documentation  | [Documentation Operating Model][guide-doc-operating-model] | [Documentation Adoption][guide-doc-adoption], [Registry Guide](operations/registry-guide.md)             |
| Navigating by role or zone | [Documentation Portal](portal/README.md)                   | [Repository Boundaries](portal/README.md#repository-boundaries), [All Docs](_generated/all_docs.rst)     |

Navigation pages are derived views. If a view conflicts with an owner surface, use the owner and fix
the view when navigation cleanup is in scope.

---

## Structural Health

`di-effect docs rebalance --config .config/tooling/docs/rebalance.toml` is an advisory
structure-health report. It separates actionable findings from justified exceptions. A large file,
flat decision series, or broad guide family is not debt by itself; it becomes debt only when the
owning surface cannot explain its role, reader path, generated projection, or retained-evidence
boundary.

Close a rebalance finding through one of four routes:

1. owner-led split into a narrower authority surface;
1. archive compression into a retained evidence ledger with redirects;
1. generator or source-metadata repair for generated projections;
1. tracked disposition policy when the physical shape is intentional and navigable.

---

## Kernel-First Authority

Read these in order when reconstructing repository intent:

1. [Tao Source Text](../system/tao.md)
1. [BP-023: Subject-Transition Kernel Blueprint][planning-subject-transition-kernel]
1. [ADR-039: Unified Subject-Transition Kernel and Docker-First Local
   Persistence][adr-unified-kernel]
1. [ADR-041: MECE Package Ontology and Extension Modes][adr-package-ontology]
1. [DEC-009: Worktree-First Local Collaboration and GitLab
   Projection][decision-worktree-gitlab-projection]
1. [BP-024: Full Mechanism Coverage and Convergence Map][planning-mechanism-coverage]
1. [BP-025: Kernel Convergence and Residue Erasure][planning-kernel-convergence]
1. [Repository Governance Operating Model][guide-repo-governance]

This chain is the minimum readable closure from source judgment to executable governance. Most daily
tasks should start from [Kernel-First Entry](#kernel-first-entry) and expand to this chain only when
authority or judgment is unclear.

---

## One Kernel, Two Rails

This repository has two derived rails under one kernel:

- `system` rail: the self-hosting repository system, including governance, tooling, documentation,
  collaboration, runtime, and proof surfaces.
- `capability` rail: the `di-effect` business and technical capability system.
- `shared` substrate: contracts, kernel shells, adapters, surfaces, and proof helpers used by both
  rails.

The governing chain is:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

The rails do not carry separate metaphysics. They share one kernel and differ only in owned subjects
and derived package shells.

---

## Layer Map

| Layer          | Meaning                                                     | Canonical surfaces                                                                                                                                                                                                                                       |
| -------------- | ----------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tao`          | source of judgment and compression                          | [system/tao.md](../system/tao.md)                                                                                                                                                                                                                        |
| `constitution` | invariants derived from Tao                                 | [system/tao.md](../system/tao.md), [BP-023](operations/blueprint/bp-023-subject-transition-kernel-blueprint.md), [ADR-039](decisions/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)                       |
| `method`       | governed change grammar and operating procedure             | [OpenSpec lifecycle](../openspec/changes/README.md), [DEC-009](decisions/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md), [Repository Governance Operating Model](guides/reference/repo-governance-operating-model.md) |
| `use`          | concrete package, runtime, collaboration, and docs surfaces | [`packages/`](../packages), `task/*` worktrees, [`tools/`](../tools), [guides/](guides/README.md)                                                                                                                                                        |
| `evidence`     | proof, replay, and judged execution                         | `var/system/chronicle.jsonl`, [Runbook Registry](guides/reference/runbook-registry.md), `var/reports/*`, `var/artifacts/*`, `var/evidence/*`                                                                                                             |

`constitution` is inside Tao. Do not add a separate `charter.md` unless the repository truly gains
an independent governance boundary that cannot remain derived from Tao.

---

## Document Roles

| Surface                                                                                                                     | Owns                                                                        | Use when                                                                                         |
| --------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| [`system/tao.md`](../system/tao.md)                                                                                         | source judgment, constitution, and boundary                                 | deciding whether a mechanism, package, or workflow should exist at all                           |
| [`openspec/specs/README.md`](../openspec/specs/README.md) and [`openspec/changes/README.md`](../openspec/changes/README.md) | live behavior, subject contracts, and change intent                         | changing subject behavior, capability semantics, acceptance criteria, or transition closure      |
| [ADRs](decisions/adr/README.md)                                                                                             | durable architecture, runtime, package, and ontology decisions              | a choice changes invariants, ownership boundaries, or long-lived structure across subjects       |
| [DECs](decisions/dec/README.md)                                                                                             | tooling, collaboration, and projection decisions under accepted constraints | architecture is already decided, but execution shape or tool policy still needs a durable ruling |
| [Guides](guides/README.md)                                                                                                  | method and use instructions                                                 | executing or auditing an accepted design                                                         |
| [Studies](studies/README.md)                                                                                                | exploratory research and evaluation                                         | the idea is not yet promoted into active truth                                                   |
| [`docs/_generated/`](_generated/all_docs.rst)                                                                               | generated projection views over owner surfaces                              | browsing derived indexes, coverage reports, inventories, and generated summaries                 |
| [API Reference](api/index.rst)                                                                                              | Sphinx API reference stubs over package docstrings                          | inspecting public API shape after behavior authority is already known                            |

Escalation rule:

1. start in `spec` when changing live behavior or acceptance semantics;
1. escalate to `ADR` when the change alters kernel, ontology, runtime boundary, or durable
   structure;
1. use `DEC` when the kernel and architecture stand, but collaboration, tooling, or projection
   policy still needs a durable decision.
1. use generated and API views only as projections; repair their owner surfaces or generators when
   they drift.

---

## Fast Paths

- Architecture and package ontology: [Framework Overview](architecture/framework-overview.md) ->
  [ADR Index](decisions/adr/adr-index.md) ->
  [ADR-041](decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
- Change lifecycle and proof closure: [OpenSpec change workflow](../openspec/changes/README.md) ->
  [Runbook Registry](guides/reference/runbook-registry.md)
- Collaboration and runtime: [DEC-009][decision-worktree-gitlab-projection] ->
  [Temporal Runtime Playbook](guides/reference/temporal-migration-playbook.md) ->
  [Docker FIRST Runtime Governance Roadmap][guide-docker-first-runtime]
- Documentation system: [Documentation Operating Model][guide-doc-operating-model] ->
  [Documentation Adoption][guide-doc-adoption] -> [Registry Guide](operations/registry-guide.md)
- Exploratory material: [Studies Index](studies/README.md) ->
  [Research Lifecycle](studies/research-lifecycle.md)

---

## Building Documentation

### Sphinx Site

Build the full documentation site (HTML):

Canonical docs build: [RUN-16](guides/reference/runbook-registry.md).

```bash
# Install documentation dependencies
python -m pip install -e "packages/di-effect-core[docs]"

# Build docs (RUN-16)
di-effect docs build
```

Output: `var/artifacts/docs/html/`

Entry points:

- Main index: [`docs/index.rst`](index.rst)
- API docs: [`docs/api/index.rst`](api/index.rst)
- Portal guide: [`docs/portal/README.md`](portal/README.md)
- SSOT index: [`docs/index.rst`](index.rst)

### Documentation Checks

Run SSOT validation gates (see [NOTICE.md](operations/notice.md)):

Canonical full gate: [RUN-01](guides/reference/runbook-registry.md). Doc-specific checks include
[SSOT-01](guides/reference/runbook-registry.md), [SSOT-02](guides/reference/runbook-registry.md),
and [SSOT-03](guides/reference/runbook-registry.md).

```bash
# Full policy gate (RUN-01)
di-effect policy run

# Doc-specific checks
# SSOT-01: doc anchors
# SSOT-02: doc naming
# SSOT-03: doc registry
# ... see operations/notice.md for full list
```

Full validation and publishing obligations: [NOTICE.md](operations/notice.md).

---

## Key References

- CI contract: [operations/ci-contract.md](operations/ci-contract.md)
- CI execution checklist: [operations/ci-checklist.md](operations/ci-checklist.md)
- Document Registry: [Registry Guide](operations/registry-guide.md)
- Documentation Debt Ledger:
  [operations/documentation-debt-ledger.md](operations/documentation-debt-ledger.md)
- Documentation Portal: [portal/README.md](portal/README.md)
- Repository Boundaries:
  [portal/README.md#repository-boundaries](portal/README.md#repository-boundaries)
- SSOT Notice: [NOTICE.md](operations/notice.md)
- Runbook Registry: [Runbook Registry](guides/reference/runbook-registry.md)
- Release Hub: [operations/release/README.md](operations/release/README.md)

---

## Documentation Statistics

Counts and size metrics are generated from the registry and metrics artifacts. Use these sources to
avoid manual drift:

- SSOT registry: [operations/registry-guide.md](operations/registry-guide.md)
- Size and link metrics: `var/artifacts/docs/metrics.json`

---

## Contributing

Documentation guidelines:

- SSOT: follow [Design Style Guide](guides/design/design-style-guide.md)
- Research: see existing [research documents](studies/README.md) for structure reference
- ADRs: use [ADR Template](decisions/adr/templates/adr-template.md)
- All docs: register in [Registry Guide](operations/registry-guide.md)

Contribution workflow:

1. Check existing docs in [Registry Guide](operations/registry-guide.md)
1. Create or update documentation
1. Run validation: `di-effect policy run` (see
   [Runbook Registry](guides/reference/runbook-registry.md))
1. Register new docs in [Registry Guide](operations/registry-guide.md)
1. Update relevant indexes

See main [CONTRIBUTING.md](../CONTRIBUTING.md) for full guidelines.

[adr-package-ontology]: decisions/adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md
[adr-unified-kernel]: decisions/adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md
[decision-worktree-gitlab-projection]: decisions/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md
[guide-doc-adoption]: guides/reference/documentation-system-adoption.md
[guide-doc-operating-model]: guides/reference/documentation-operating-model.md
[guide-docker-first-runtime]: guides/reference/docker-first-runtime-governance-roadmap.md
[guide-repo-governance]: guides/reference/repo-governance-operating-model.md
[planning-kernel-convergence]: operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
[planning-mechanism-coverage]: operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md
[planning-subject-transition-kernel]: operations/blueprint/bp-023-subject-transition-kernel-blueprint.md
