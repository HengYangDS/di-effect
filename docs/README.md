# DI+Effect Documentation

This repository now reads kernel-first. The shortest complete path starts from the Tao
system and only then expands into architecture, package shells, operations, and studies.

- **Last Updated**: 2026-04-11
- **Reference map**: This document

______________________________________________________________________

## Kernel-First Entry

Read these in order when reconstructing repository intent:

1. [Tao Source Text](../system/tao.md)
1. [BP-023: Subject-Transition Kernel Blueprint](operations/blueprint/bp-023-claim-centric-living-system-blueprint.md)
1. [ADR-039: Unified Subject-Transition Kernel and Docker-First Local Persistence](adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)
1. [ADR-041: MECE Package Ontology and Extension Modes](adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
1. [DEC-009: Worktree-First Local Collaboration and GitLab Projection](dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md)
1. [BP-024: Full Mechanism Coverage and Convergence Map](operations/blueprint/bp-024-full-mechanism-coverage-and-convergence-map.md)
1. [BP-025: Kernel Convergence and Residue Erasure](operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md)
1. [Repository Governance Operating Model](guides/reference/repo-governance-operating-model.md)

This chain is the minimum readable closure from source judgment to executable governance.

______________________________________________________________________

## One Kernel, Two Rails

This repository has two derived rails under one kernel:

- `system` rail: the self-hosting repository system, including governance, tooling,
  documentation, collaboration, runtime, and proof surfaces.
- `capability` rail: the `di-effect` business and technical capability system.
- `shared` substrate: contracts, kernel shells, adapters, surfaces, and proof helpers used by both rails.

The governing chain is:

`tao -> subject -> contract -> ir -> transition -> inscription -> chronicle -> evolve`

The rails do not carry separate metaphysics. They share one kernel and differ only in owned subjects
and derived package shells.

______________________________________________________________________

## Layer Map

| Layer          | Meaning                                                     | Canonical surfaces                                                                                                                                                                                                                             |
| -------------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `tao`          | source of judgment and compression                          | [system/tao.md](../system/tao.md)                                                                                                                                                                                                              |
| `constitution` | invariants derived from Tao                                 | [system/tao.md](../system/tao.md), [BP-023](operations/blueprint/bp-023-claim-centric-living-system-blueprint.md), [ADR-039](adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md)                     |
| `method`       | governed change grammar and operating procedure             | [OpenSpec lifecycle](../openspec/changes/README.md), [DEC-009](dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md), [Repository Governance Operating Model](guides/reference/repo-governance-operating-model.md) |
| `use`          | concrete package, runtime, collaboration, and docs surfaces | [`packages/`](../packages/), `task/*` worktrees, [`tools/`](../tools/), [guides/](guides/README.md)                                                                                                                                            |
| `evidence`     | proof, replay, and judged execution                         | `var/system/chronicle.jsonl`, [Runbook Registry](guides/reference/runbook-registry.md), `var/reports/*`, `var/artifacts/*`, `var/evidence/*`                                                                                                   |

`constitution` is inside Tao. Do not add a separate `charter.md` unless the repository truly gains
an independent governance boundary that cannot remain derived from Tao.

______________________________________________________________________

## Document Roles

| Surface                                                                                                                     | Owns                                                                        | Use when                                                                                         |
| --------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| [`system/tao.md`](../system/tao.md)                                                                                         | source judgment, constitution, and boundary                                 | deciding whether a mechanism, package, or workflow should exist at all                           |
| [`openspec/specs/README.md`](../openspec/specs/README.md) and [`openspec/changes/README.md`](../openspec/changes/README.md) | live behavior, subject contracts, and change intent                         | changing subject behavior, capability semantics, acceptance criteria, or transition closure      |
| [ADRs](adr/README.md)                                                                                                       | durable architecture, runtime, package, and ontology decisions              | a choice changes invariants, ownership boundaries, or long-lived structure across subjects       |
| [DECs](dec/README.md)                                                                                                       | tooling, collaboration, and projection decisions under accepted constraints | architecture is already decided, but execution shape or tool policy still needs a durable ruling |
| [Guides](guides/README.md)                                                                                                  | method and use instructions                                                 | executing or auditing an accepted design                                                         |
| [Studies](studies/README.md)                                                                                                | exploratory research and evaluation                                         | the idea is not yet promoted into active truth                                                   |

Escalation rule:

1. start in `spec` when changing live behavior or acceptance semantics;
1. escalate to `ADR` when the change alters kernel, ontology, runtime boundary, or durable structure;
1. use `DEC` when the kernel and architecture stand, but collaboration, tooling, or projection policy still needs a durable decision.

______________________________________________________________________

## Fast Paths

- Architecture and package ontology: [Framework Overview](architecture/framework-overview.md) -> [ADR Index](adr/adr-index.md) -> [ADR-041](adr/accepted/adr-041-mece-package-ontology-and-extension-modes.md)
- Change lifecycle and proof closure: [OpenSpec change workflow](../openspec/changes/README.md) -> [Runbook Registry](guides/reference/runbook-registry.md)
- Collaboration and runtime: [DEC-009](dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md) -> [Temporal Runtime Playbook](guides/reference/temporal-migration-playbook.md) -> [Docker FIRST Runtime Governance Roadmap](guides/reference/docker-first-runtime-governance-roadmap.md)
- Exploratory material: [Studies Index](studies/README.md)

______________________________________________________________________

## Building Documentation

### Sphinx Site

Build the full documentation site (HTML):

Canonical docs build: [RUN-16](guides/reference/runbook-registry.md).

```bash
# Install documentation dependencies
python -m pip install -e "packages/di-effect-core[docs]"

# Build docs (RUN-16)
python -m scripts.run.run_docs
```

Output: `var/artifacts/docs/html/`

Entry points:

- Main index: [`docs/index.rst`](index.rst)
- API reference: [`docs/api/index.rst`](api/index.rst)
- Portal guide: [`docs/portal/README.md`](portal/README.md)
- SSOT index: [`docs/index.rst`](index.rst)

### Documentation Checks

Run SSOT validation gates (see [NOTICE.md](operations/notice.md)):

Canonical full gate: [RUN-01](guides/reference/runbook-registry.md). Doc-specific checks include
[SSOT-01](guides/reference/runbook-registry.md), [SSOT-02](guides/reference/runbook-registry.md),
and [SSOT-03](guides/reference/runbook-registry.md).

```bash
# Full policy gate (RUN-01)
python -m scripts.run.run_policy

# Doc-specific checks
# SSOT-01: doc anchors
# SSOT-02: doc naming
# SSOT-03: doc registry
# ... see operations/notice.md for full list
```

Full validation and publishing obligations: [NOTICE.md](operations/notice.md).

______________________________________________________________________

## Key References

- CI contract: [operations/ci-contract.md](operations/ci-contract.md)
- CI execution checklist: [operations/ci-checklist.md](operations/ci-checklist.md)
- Document Registry: [Registry Guide](operations/registry-guide.md)
- SSOT Notice: [NOTICE.md](operations/notice.md)
- Runbook Registry: [Runbook Registry](guides/reference/runbook-registry.md)
- Release Hub: [operations/release/README.md](operations/release/README.md)

______________________________________________________________________

## Documentation Statistics

Counts and size metrics are generated from the registry and metrics artifacts. Use these sources to
avoid manual drift:

- SSOT registry: [operations/registry-guide.md](operations/registry-guide.md)
- Size and link metrics: `var/artifacts/docs/metrics.json`

______________________________________________________________________

## Contributing

Documentation guidelines:

- SSOT: follow [Design Style Guide](guides/design/design-style-guide.md)
- Research: see existing [research documents](studies/README.md) for structure reference
- ADRs: use [ADR Template](adr/templates/adr-template.md)
- All docs: register in [Registry Guide](operations/registry-guide.md)

Contribution workflow:

1. Check existing docs in [Registry Guide](operations/registry-guide.md)
1. Create or update documentation
1. Run validation: `python -m scripts.run.run_policy` (see
   [Runbook Registry](guides/reference/runbook-registry.md))
1. Register new docs in [Registry Guide](operations/registry-guide.md)
1. Update relevant indexes

See main [onboarding/contributing.md](onboarding/contributing.md) for full guidelines.
