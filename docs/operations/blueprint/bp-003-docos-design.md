---
Status: stable
Date: 2026-04-14
---

# DocOS Repo-Wide Landing Blueprint (Repo-Wide / Agent-Ready)

- **Status**: Active
- **Last Updated**: 2026-06-06

## Problem Statement

### First Principles

A documentation system is not just "put Markdown into one directory." It must satisfy five
non-negotiable constraints at the same time:

1. **Truth**: distinguish source-of-truth content from derived explanation.
1. **Findability**: both humans and agents must be able to locate the correct document quickly.
1. **Changeability**: code and process changes must map to systematic documentation updates.
1. **Locality**: some documents must stay next to the surface they serve.
1. **Machine Actionability**: agents, CI, and scripts must be able to scan, classify, and validate
   documentation as an asset class.

If any of these constraints is missing, documentation decays: truth becomes mixed, search fails,
updates become expensive, or agent entrypoints break.

### What "Full Coverage" Means

In this blueprint, full coverage does not stop at [`docs/`](../../README.md). It covers every
tracked documentation asset in the repository except `var/` runtime output:

- human-facing documents such as `.md`, `.rst`, and selected `.txt` files,
- machine-facing documents such as `.yaml`, `.yml`, `.toml`, and `.json` files that carry
  specification, configuration, or protocol meaning,
- co-located documentation such as `README.md`, templates, runbooks, skills, MCP config, and
  OpenSpec proposal / spec artifacts,
- archive and historical documentation such as ADR / DEC archive, OpenSpec archive, and planning
  archive, and
- portal and index metadata such as the registry, taxonomy, contracts, stable paths, redirects, and
  catalog.

`var/` is explicitly excluded because it is runtime output and evidence storage, not design input or
long-term knowledge truth.

### Fundamental Gaps in the Current Design

The current direction is correct, but three essential gaps remain:

1. It is still a docs-only design bounded by [`docs/`](../../README.md), not a true repo-wide
   design.
1. It treats agents as secondary readers instead of first-class consumers.
1. It tries to solve all documentation problems through one physical directory and therefore ignores
   the necessity of co-located documentation.

A correct DocOS should not mean "move every document into [`docs/`](../../README.md)." It should
mean:

> Govern documentation assets distributed across the repository through one control plane and expose
> a logically complete, physically distributed documentation system through one portal, one catalog,
> one contract layer, and one index surface.

### Relationship to the Formal Reference Surfaces

This file is the repository-local landing blueprint. It explains how the mechanism lands in this
repository.

More general and reusable definitions live in:

1. [`documentation-operating-model.md`][guide-documentation-operating-model]
1. [`documentation-system-adoption.md`][guide-documentation-system-adoption]

Their division of labor is:

1. `documentation-operating-model.md`: reusable mechanism, tooling boundary, and control-plane
   model.
1. `documentation-system-adoption.md`: formal adoption contract and stabilization boundary for this
   repository.
1. This blueprint: how this repository performs the actual restructuring and migration.

---

## Documentation Asset Panorama (Excluding `var/`)

### Partitioning Principle

Every documentation asset must answer three questions:

1. Who does it serve: human, agent, or both?
1. What knowledge class does it belong to: canonical, co-located, machine, generated, or archive?
1. What authority level does it hold: source-of-truth, derived, or historical?

### Physical Zones

| Physical Zone                                                                                                           | Typical Content                                             | Why It Must Stay In Place                                                             | DocOS Role            |
| ----------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------- | ------------------------------------------------------------------------------------- | --------------------- |
| [`docs/`](../../README.md)                                                                                              | SSOT, planning, research, blueprint, portal                 | central human-facing presentation                                                     | canonical hub         |
| [`rules/`](../../../rules/README.md)                                                                                    | agent entrypoints, execution protocol, engineering rules    | agents need a stable direct path tied to repo-root semantics                          | operational authority |
| [`skills/`](../../../skills/README.md)                                                                                  | `SKILL.md`, `references/`, `skills/*/agents/interface.yaml` | skill packages are distributable capability units and must stay co-located            | capability docs       |
| [`openspec/specs/`](../../../openspec/specs/README.md) and [`openspec/changes/`](../../../openspec/changes/README.md)   | live specs, changes, archive                                | OpenSpec is itself a specification asset and must not be broken by portal reshuffling | spec/change corpus    |
| [`tools/`](../../../tools/README.md)                                                                                    | tool READMEs and integration notes                          | tool documentation belongs next to the tool surface                                   | tool-local docs       |
| [`packages/`](../../../packages/)                                                                                       | package READMEs and package-local design notes              | package documentation must stay near code boundaries                                  | package docs          |
| [`examples/`](../../../examples/README.md)                                                                              | learning guides and experiment notes                        | examples and example code must be maintained together                                 | example docs          |
| root README, [`.github/`](../../../.github/), [`.gitlab/`](../../../.gitlab/), [`.config/`](../../../.config/README.md) | README, PR / MR templates, policy config documentation      | these surfaces directly drive collaboration and automation                            | governance surface    |

### Key Conclusions

1. Logical centralization is not the same as physical centralization.
1. [`docs/`](../../README.md) should be the unified portal and specification center, but not the
   only place where documents may live.
1. Non-`docs/` documents must be governed logically through the registry and portal, not forced into
   relocation.
1. Any restructure that breaks direct agent entrypaths is incorrect by design.

---

## Framework Stack

### Diataxis: Organize by User Intent

[Diataxis](https://diataxis.fr/) remains the foundation because it solves user-intent classification
rather than physical file layout:

- `tutorial`: learning-oriented
- `how-to`: task-oriented
- `reference`: fact-oriented
- `explanation`: understanding-oriented

Diataxis solves only part of the problem. This repository also needs three additional layers.

### Content Catalog: Govern Distributed Documentation

DocOS needs a content-catalog model inspired by systems such as Backstage TechDocs:

1. documents may stay in multiple physical areas,
1. all governed documents must enter one catalog,
1. the catalog drives portal navigation, ownership, lifecycle rules, validation, and search weight.

The catalog is the control plane; directory trees are storage.

### Docs-as-Code: Bring Documentation Into CI

The current `Sphinx + MyST + checks + pytest + OpenSpec` strengths must be preserved:

1. documents change with code,
1. documents are validated in CI,
1. document status is traceable, reviewable, and archivable.

### Stable Paths: Protect Agents and Automation

This is the missing first-principles layer in the current design:

1. redirects may help humans,
1. redirects are not enough for agents because agents depend on real file paths,
1. therefore the repository must declare a stable-path set that cannot be moved casually.

Stable-path discipline has higher priority than directory neatness.

### Rendering Framework Decision

Recommendation: keep `Sphinx + MyST` as the rendering layer and introduce the catalog model instead
of switching frameworks.

Reasoning:

1. the repository already uses Sphinx, and the migration cost to Docusaurus or Antora is not
   justified,
1. Sphinx remains strongest for API autodoc, cross-references, and build gates, and
1. the missing capability is not a new site engine but a repo-wide catalog, stable-path contract,
   sidecar metadata, and agent manifest.

### Reusable Packages Before Script Piles

To make DocOS reusable across repositories, the implementation boundary must stay clear:

1. reusable control-plane logic belongs in packages first and scripts second,
1. scripts provide orchestration and operator UX only, and
1. mature third-party capabilities should be reused instead of reimplemented.

In this repository that means:

- `di_effect_tooling.docs.*` owns reusable DocOS logic,
- repository-local command-plane entries orchestrate batches and operator workflow, and
- repo-specific rollout planning, execution, and reporting must converge into package code rather
  than accumulate as wrapper-only semantics.

### Selected Design: Subject-Authority Graph

The repository considered three landing designs:

| Design                      | What it optimizes                                | Result                                                                                        |
| --------------------------- | ------------------------------------------------ | --------------------------------------------------------------------------------------------- |
| Directory-first IA refactor | visual neatness and browser familiarity          | rejected because it makes path layout look like truth and conflicts with stable-path locality |
| Lifecycle overlay           | explicit rough-to-mature workflow                | rejected because it adds a second lifecycle beside OpenSpec, work tracking, and archive rules |
| Subject-authority graph     | one current authority chain per governed subject | selected because it preserves SSOT, MECE, locality, and DRY                                   |

The selected design makes DocOS a knowledge-inscription system, not a new knowledge hierarchy. A
document is current only when its Subject, Role, State, and Relation place it in the current
authority chain. Portal pages, collections, generated indexes, and agent manifests are views over
that chain; they never own truth.

Rough knowledge already has legal homes:

| Rough knowledge kind          | Existing home                                                 | Promotion path                                        |
| ----------------------------- | ------------------------------------------------------------- | ----------------------------------------------------- |
| change intent or design draft | [`openspec/changes/`](../../../openspec/changes/)             | accepted spec, ADR, DEC, guide, operation, or archive |
| external research             | [`docs/studies/`](../../studies/)                             | decision, guide, operation, or archived dossier       |
| implementation-local notes    | package, tool, skill, or example-local README                 | owner README, guide, reference, or removal            |
| recoverable execution notes   | operations surfaces or narrow planning compatibility surfaces | operation, runbook, Chronicle evidence, or archive    |

No new `workbench`, lifecycle registry, or physical top-level hierarchy is required. Evolution is a
relation change: draft becomes active, active becomes superseded, generated views rebuild, and
historical evidence stays searchable without acting as authority.

---

## User Model: Humans and Agents as Peers

### Four First-Class Users

1. users who integrate and consume `di-effect`,
1. contributors who change code, docs, and tests,
1. operators who maintain CI, the control plane, and runtime environments, and
1. AI agents that read, modify, validate, and coordinate.

### Agents Are System Consumers, Not a Special Appendix

Agents do not need more prose. They need:

1. stable entrypoints,
1. machine-readable catalogs,
1. authority order,
1. impact mapping between code and documentation, and
1. consistent classification for YAML/TOML/JSON machine documents.

Therefore DocOS must provide three explicit outputs:

1. a human portal,
1. an agent manifest, and
1. a stable-path contract.

### Agent-Friendly Constraints

1. [`rules/agents/agents.md`](../../../rules/agents/agents.md),
   [`rules/guidelines.md`](../../../rules/guidelines.md), and critical SSOT / runbook paths must be
   on the stable-path list.
1. Redirects do not count as compatibility for agent entrypoints; either the real file stays in
   place or a real compatibility layer exists.
1. Non-Markdown machine docs must have sidecar or registry metadata.
1. Portal navigation, registry, and checks must cover documentation outside
   [`docs/`](../../README.md).

---

## Repo-Wide DocOS Architecture

### Three Main Layers

```text
Experience Plane
  - Sphinx portal
  - search, navigation, landing pages, cross-links
  - human-first, but exportable as machine index

Control Plane
  - registry.toml
  - taxonomy.toml
  - contracts.toml
  - stable_paths.toml
  - redirects.toml
  - collections.toml
  - catalog.json (generated)
  - checks, reports, freshness, impact analysis

Storage Plane
  - docs/
  - rules/
  - skills/
  - openspec/
  - tools/
  - packages/
  - examples/
  - root templates and config docs
```

To keep tooling from becoming an undifferentiated pile, one more layer is required for the landing:

```text
Reusable Package Layer
  - di_effect_tooling.docs.runtime.paths
  - di_effect_tooling.docs.docos.control_plane
  - di_effect_tooling.docs.docos.rollout.planning
  - di_effect_tooling.docs.docos.rollout.control
  - future catalog, contract, and integration slices
```

Boundary rule:

1. packages own reusable abstractions,
1. scripts own batch execution and operator UX,
1. docs own normative contracts, and
1. implementation must not collapse back into script piles or an unbounded `tooling` surface.

### Relationship to Adjacent Planes

DocOS is not the only plane in the repository. Two adjacent planes must remain explicit:

| Plane                       | Role in This Repository                                              | Interface to DocOS                                                                                           |
| --------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------ |
| work-tracking control plane | repo-local control-plane authority with GitLab projection / delivery | owns task state, responsibility, and cutover / review flow; DocOS records contracts and discoverability only |
| run plane                   | Docker-first runtime, workers, CI, validation scripts                | owns executable proof; DocOS records entrypoints, rules, and evidence locations                              |

A complete loop therefore looks like this:

1. OpenSpec defines change intent, deltas, design, and tasks.
1. DocOS governs knowledge classification, stable paths, catalog, and documentation gates.
1. `control_plane` and GitLab projection govern delivery flow, state, and collaboration boundaries.
1. Docker / CI / runtime govern execution proof and evidence.

These four surfaces must compose cleanly without swallowing each other.

### Logical Domains

Logical domains are for navigation and governance, not for one-to-one mapping to physical paths.

| Logical Domain | Main Content                                          | Typical Physical Sources                                                                                                                         |
| -------------- | ----------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| `onboarding`   | getting started, install, contribution                | [`docs/`](../../README.md), root [README](../../../README.md)                                                                                    |
| `architecture` | core architecture, DSL, type system, lifecycle        | [`docs/architecture/`](../../architecture/)                                                                                                      |
| `guides`       | how-to, usage, operations guidance                    | [`docs/guides/`](../../guides/), [`tools/`](../../../tools/README.md)                                                                            |
| `reference`    | glossary, commands, API, runbook indices              | [`docs/`](../../README.md), [`packages/`](../../../packages/), [`tools/`](../../../tools/README.md)                                              |
| `decisions`    | ADR and DEC                                           | [`docs/adr/`](../../adr/README.md), [`docs/dec/`](../../dec/README.md)                                                                           |
| `planning`     | roadmap, program, migration plan                      | [`docs/planning/`](../../planning/README.md)                                                                                                     |
| `operations`   | CI, control plane, runtime, blueprint                 | [`docs/`](../../README.md), [`docs/operations/blueprint/`](./README.md)                                                                          |
| `research`     | external study and evaluation                         | [`docs/studies/`](../../studies/)                                                                                                                |
| `agentic`      | agent protocol, MCP, coordination, workspace          | [`rules/`](../../../rules/README.md), [`tools/mcp/`](../../../tools/mcp/README.md), [`docs/`](../../README.md)                                   |
| `governance`   | policy, templates, contribution boundaries            | [`rules/`](../../../rules/README.md), [`.github/`](../../../.github/), [`.gitlab/`](../../../.gitlab/), [`.config/`](../../../.config/README.md) |
| `packages`     | package READMEs and package-surface notes             | `packages/*/README.md`                                                                                                                           |
| `examples`     | example navigation and experiment notes               | [`examples/`](../../../examples/README.md)                                                                                                       |
| `specs`        | OpenSpec capability specs, proposals, archive indices | [`openspec/`](../../../openspec/)                                                                                                                |

### Knowledge Classes

Beyond Diataxis, every asset also needs the `knowledge_class` label from
[`taxonomy.toml`](../../_meta/taxonomy.toml). This field answers the Role axis; it must not
duplicate `authority`, `status`, or physical zone.

| Knowledge Class | Meaning                                          | Typical Example                                                |
| --------------- | ------------------------------------------------ | -------------------------------------------------------------- |
| `normative`     | decides intent, boundaries, or allowed behavior  | Tao, OpenSpec specs, ADR, DEC, policy-like reference surfaces  |
| `procedural`    | tells humans or agents how to act                | guides, runbooks, onboarding, operational checklists           |
| `descriptive`   | explains shape, context, or implementation model | architecture explanations, dossiers, glossary-style references |
| `archival`      | preserves history without current authority      | superseded planning, archived ADR/DEC, archived research       |

### Triple-Identity Model

Every documentation asset must have three identities in DocOS:

1. physical identity: its real path,
1. logical identity: Subject, doc type, and knowledge class, and
1. governance identity: authority, State, Relation, owner, validation rule, and stable-path
   requirement.

All three identities are required if DocOS is to support distributed storage with unified logic.

---

## Control-Plane Design

### Registry: One Documentation Catalog

[`docs/_meta/registry.toml`](../../_meta/registry.toml) should no longer list only
[`docs/`](../../README.md). It should list governed documentation assets across the repository.

Recommended fields:

```toml
[[doc]]
id = "rules-agents-entrypoint"
path = "rules/agents/agents.md"
zone = "rules"
format = "md"
logical_domain = "agentic"
subject = "agent-runtime"
doc_type = "reference"
knowledge_class = "normative"
audience = "agent"
authority = "canonical"
status = "active"
owner = "architecture-committee"
canonical_for = ["agent-runtime"]
portal = true
stable_path = true
render = true
last_updated = "2026-03-22"
```

Key rules:

1. `path` must be the real repository path.
1. `portal=true` means the document enters site navigation; it does not mean the file must live in
   [`docs/`](../../README.md).
1. `stable_path=true` means path changes require explicit compatibility handling.
1. `render=false` is valid for machine docs or index-only surfaces.

### Metadata: Frontmatter and Sidecars Together

Not every asset should carry inline frontmatter.

| Asset Type                                        | Metadata Strategy                                               |
| ------------------------------------------------- | --------------------------------------------------------------- |
| `.md` / `.rst` human documents                    | frontmatter or a standard header block                          |
| `.yaml` / `.yml` / `.toml` / `.json` machine docs | sidecar such as `<file>.docmeta.toml` or registry-only metadata |
| generated documents                               | generator writes registry entries plus provenance               |
| archive documents                                 | minimal registry fields plus historical marker                  |

### Control Objects

DocOS already has the required control objects. The target is to make them more precise, not to add
a parallel lifecycle system:

1. [`stable_paths.toml`](../../_meta/stable_paths.toml) for paths that agents, CI, and external
   references must not lose,
1. [`collections.toml`](../../_meta/collections.toml) for portal collections and grouped navigation,
1. [`catalog.json`](../../_meta/catalog.json) generated for search, agents, and scripts,
1. [`ownership.toml`](../../_meta/ownership.toml) for owner and review-cadence mapping, and
1. provenance mapping for generated documents.

### Stable-Path Contract

The stable-path set must include at least:

1. [`rules/agents/agents.md`](../../../rules/agents/agents.md)
1. [`rules/agents/protocol/autonomy.md`](../../../rules/agents/protocol/autonomy.md)
1. [`rules/agents/protocol/coordination.md`][policy-coordination]
1. [`rules/guidelines.md`](../../../rules/guidelines.md)
1. [`docs/README.md`](../../README.md), with compatibility preserved if it ever moves
1. key runbook, repo-layout, and autonomous-execution reference documents
1. every OpenSpec capability `spec.md` under [`openspec/specs/`](../../../openspec/specs/README.md)
1. [`openspec/changes/template.md`](../../../openspec/changes/template.md)
1. skill interfaces under `skills/*/agents/interface.yaml`

Rules:

1. stable paths must not be renamed or deleted casually,
1. if migration is unavoidable, add compatibility first and migrate consumers second, and
1. redirects alone are not enough for agent entrypoints.

---

## Contracts and Lifecycle

### Contract Levels

| Level           | Applies To                                                        | Minimum Requirement                                                        | Consequence of Violation |
| --------------- | ----------------------------------------------------------------- | -------------------------------------------------------------------------- | ------------------------ |
| `L1-strict`     | core canonical docs, ADR / DEC, agent entrypoints, OpenSpec specs | complete metadata, owner, review cadence, stable path, anchors, uniqueness | block merge              |
| `L2-standard`   | guides, operations, package/tool READMEs, portal docs             | metadata, registry entry, naming, freshness                                | block merge              |
| `L3-light`      | research, examples, supporting notes                              | title, last-updated, registry entry                                        | warning plus auto-issue  |
| `L4-machine`    | YAML/TOML/JSON machine docs                                       | registry or sidecar metadata, schema validation, declared consumers        | block merge              |
| `L5-historical` | archive, superseded planning, historical docs                     | historical marker, provenance, controlled update rules                     | controlled updates only  |

### State and Relation

State is not a standalone lifecycle owner. It is the smallest answer to whether a document can guide
current action.

Definitions:

1. `draft`: created or retained for review, but not current authority.
1. `active`: usable for action inside its declared Subject and Role.
1. `superseded`: replaced by a named current authority.
1. `archived`: retained as historical evidence.
1. `generated`: rebuildable projection that never owns truth.

Relation fields explain how state was reached:

1. `canonical_for`: the Subject for which the document is current authority.
1. `derived_from`: the canonical input or generator source for a projection.
1. `supersedes` / `superseded_by`: the replacement chain.
1. `evidence_refs`: proof, Chronicle, report, or decision refs that justify currentness.

`stale` is a validation finding, not a durable state. It is derived from ownership and review
cadence.

### Archive Principle

Archive is not a junk drawer. It is a governed historical layer:

1. provenance must remain,
1. the archive reason must remain explicit,
1. archived documents must no longer act as active authority, and
1. the portal may down-rank them while the catalog still keeps them searchable.

---

## Automation and Gates

### Repo-Wide Checks

Existing `check_doc_*` coverage must expand from [`docs/`](../../README.md) into repo-wide DocOS
governance:

1. registry validation: all governed assets must appear in the registry,
1. contract validation: enforce required fields by level,
1. naming validation: zone-aware naming under one taxonomy,
1. freshness validation: track stale documents by owner and review cadence,
1. anchor validation: validate renderable documents,
1. size validation: apply human-document size rules without forcing them onto machine docs.

### New Checks

DocOS also needs:

1. `check_doc_stable_paths` to block broken stable-path contracts,
1. `check_doc_sidecars.py` to enforce metadata on machine docs,
1. `check_doc_catalog_sync` to keep the portal and registry aligned,
1. `check_doc_zone_rules` for zone-specific contracts such as `rules/`, `skills/`, and `openspec/`,
1. `check_doc_renderability` to guarantee Sphinx / MyST inclusion, and
1. `check_machine_doc_schema.py` to validate machine-doc schemas for skills, MCP config, and
   representative policy TOML.

### Generated Artifacts

CI should additionally generate:

1. [`docs/_meta/catalog.json`](../../_meta/catalog.json)
1. [`docs/_meta/health-report.md`](../../_meta/health-report.md)
1. stale reports under the relevant scope through repository reporting scripts, and
1. [`docs/_meta/agent_manifest.json`](../../_meta/agent_manifest.json)

The agent manifest should expose a minimum stable entrypoint set, authority order, critical document
indices, and machine-doc mappings.

---

## Relationship Among OpenSpec, Rules, Skills, and DocOS

### OpenSpec

OpenSpec governs change semantics and specification evolution, not the full documentation system.

1. [`openspec/specs/`](../../../openspec/specs/README.md) defines required behavior,
1. [`openspec/changes/`](../../../openspec/changes/README.md) defines proposals and delta specs, and
1. [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md) keeps historical
   change evidence.

DocOS does not replace OpenSpec. It only catalogs OpenSpec assets, exposes them through portal
navigation, and validates their metadata, stable paths, and archive rules.

### Rules

[`rules/`](../../../rules/README.md) is an operational authority surface, not a miscellaneous doc
area. It must be treated as a first-class governed zone because it defines:

1. agent entrypoints,
1. engineering guidance,
1. autonomy and coordination protocol, and
1. rule and lint baselines.

### Skills

[`skills/`](../../../skills/README.md) is a capability-package documentation surface:

1. `SKILL.md` explains a capability to humans and agents,
1. `references/` carries background material, and
1. `skills/*/agents/interface.yaml` is the machine document surface.

Skills must enter the same catalog while remaining physically co-located.

---

## Complete Workflow

```text
Need / change intent
  -> OpenSpec change proposal
  -> impact analyzer identifies affected code and documentation assets
  -> author updates code, tests, docs, and machine docs
  -> repo-wide checks validate registry, contracts, stable paths, schemas, and anchors
  -> Sphinx portal rebuild + catalog rebuild
  -> merge
  -> stale review / archive / health reporting continue over time
```

[guide-documentation-operating-model]: ../../guides/reference/documentation-operating-model.md
[guide-documentation-system-adoption]: ../../guides/reference/documentation-system-adoption.md
[policy-coordination]: ../../../rules/agents/protocol/coordination.md
