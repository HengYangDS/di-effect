# Documentation System Adoption Contract

- **Status**: Active
- **Last Updated**: 2026-06-08
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Purpose

Declare the **project-level canonical adoption** of the documentation operating model so that the
repository has a stable Markdown contract answering four questions without ambiguity:

1. Which DocOS documents are canonical?
1. Which documents are reusable mechanism vs. repository-specific instantiation?
1. Which assets outside [`docs/`](../../README.md) are part of the governed documentation surface?
1. Which items are implementation blueprints, not the canonical operating contract?

This document is intentionally repository-specific. It turns the reusable operating model into a
clear adoption contract for this repository.

---

## Canonical Set

The canonical documentation-system set for this repository is:

| Role                         | Canonical artifact                                                                                       | Why it exists                                                                    |
| ---------------------------- | -------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| General mechanism            | [`documentation-operating-model.md`](documentation-operating-model.md)                                   | reusable documentation operating model that can be adopted by other repositories |
| Repository adoption contract | [`documentation-system-adoption.md`](documentation-system-adoption.md)                                   | defines how the reusable model is instantiated here                              |
| Repository rollout blueprint | [`../../operations/blueprint/bp-003-docos-design.md`](../../operations/blueprint/bp-003-docos-design.md) | records the repository-specific restructuring blueprint and migration logic      |
| OpenSpec workflow contract   | [`spec-workflow.md`](spec-workflow.md)                                                                   | defines how spec/change lifecycle integrates with repository governance          |
| Agent authority entry        | [`rules/agents/agents.md`](../../../rules/agents/agents.md)                                              | gives Agents stable authority order and required reading                         |

These documents serve different roles and must not be collapsed into a single oversized file.

---

## Repository Constitution

For this repository, DocOS means knowledge sedimentation over the Tao chain:

`observation -> shaped intent -> current authority -> derived view -> historical evidence`

This is not a new lifecycle beside OpenSpec, worktree coordination, ADR/DEC, or runtime evidence. It
is the documentation interpretation of the existing repository system:

| Layer              | Repository surface                                                                 | DocOS interpretation                                     |
| ------------------ | ---------------------------------------------------------------------------------- | -------------------------------------------------------- |
| Source judgment    | [`system/tao.md`](../../../system/tao.md)                                          | compression, boundary, and entity discipline             |
| Change intent      | [`openspec/changes/README.md`](../../../openspec/changes/README.md)                | rough-to-accepted transition evidence                    |
| Current authority  | live OpenSpec specs, ADR/DEC, guides, operations, registry                         | one authority chain per governed subject                 |
| Derived experience | portal, zones, collections, generated catalog, agent manifest                      | reader and machine views over current authority          |
| Historical memory  | archive paths, superseded decisions, studies, planning evidence, closeout material | evidence that explains change without guiding new action |

The repository therefore adopts one constitutional invariant:

> Add no new DocOS entity when existing metadata, relation, generated view, or OpenSpec state can
> express the distinction without ambiguity.

---

## Sedimented Project Contract

The following points are now considered formally sedimented in the project surface:

1. **The reusable mechanism is canonical**.

   - [Documentation Operating Model](documentation-operating-model.md) is the general Documentation
     Operating Model.
   - It is no longer a temporary design note.

1. **The project-specific adoption is canonical**.

   - This document is the repository adoption contract.
   - It explains how the general model is applied here.

1. **The blueprint remains an implementation blueprint**.

   - [BP-003: DocOS Design](../../operations/blueprint/bp-003-docos-design.md) remains the local
     migration and restructuring blueprint.
   - It is normative for rollout sequencing, but it is not the reusable cross-project mechanism.

1. **OpenSpec remains the normative spec/change layer**.

   - [`openspec/specs/README.md`](../../../openspec/specs/README.md) and
     [`openspec/changes/README.md`](../../../openspec/changes/README.md) are not replaced by DocOS.
   - DocOS consumes OpenSpec outputs and governs discoverability, indexing, and compatibility.
   - OpenSpec artifacts, work-tracking provider state, and runtime validation evidence are three
     different surfaces and must not be collapsed into one control bucket.

1. **Documentation assets outside [`docs/`](../../README.md) are governed assets**.

   - [`rules/`](../../../rules/README.md), [`skills/`](../../../skills/README.md),
     [`openspec/specs/README.md`](../../../openspec/specs/README.md),
     [`openspec/changes/README.md`](../../../openspec/changes/README.md), package READMEs under the
     [`packages/`](../../../packages/) surface (`packages/di-effect-*/README.md`),
     [`tools/`](../../../tools/README.md) tool READMEs, [`examples/`](../../../examples/README.md)
     example docs, and selected machine-doc surfaces belong to the governed documentation system.

1. **Reusable DocOS capability belongs in packages before scripts**.

   - Shared DocOS control-plane logic should live under package modules such as
     `di_effect_tooling.docs.*`.
   - Repository scripts remain thin entrypoints for orchestration, rollout sequencing, and
     operator-facing execution.

1. **The subject-authority graph is the organizing model**.

   - Each governed subject has one current authority chain.
   - Portal pages, generated indexes, fact ledgers, and agent manifests are derived views.
   - Rough, exploratory, or historical documents remain valid only when their state and relation
     make that role explicit.

---

## Repository Documentation Zones

This repository adopts the following physical zones as first-class documentation zones:

| Zone                                                                                                                                  | Status in this repository | Canonical role                                |
| ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------- | --------------------------------------------- |
| [`docs/`](../../README.md)                                                                                                            | canonical                 | portal-oriented project documentation hub     |
| [`rules/`](../../../rules/README.md)                                                                                                  | canonical                 | operational authority and Agent entrypoints   |
| [`skills/`](../../../skills/README.md)                                                                                                | canonical                 | capability-local documentation + machine docs |
| [`openspec/specs/README.md`](../../../openspec/specs/README.md) + [`openspec/changes/README.md`](../../../openspec/changes/README.md) | canonical                 | normative specification/change corpus         |
| [`packages/`](../../../packages/)                                                                                                     | governed                  | package-local explanatory surfaces            |
| [`examples/`](../../../examples/README.md)                                                                                            | governed                  | example-local narrative surfaces              |
| [`tools/`](../../../tools/README.md)                                                                                                  | governed                  | tool-local onboarding and operating notes     |
| root / workflow templates / [`.config/`](../../../.config/README.md)                                                                  | governed                  | collaboration and governance surfaces         |

`var/` is explicitly excluded from the design-input documentation system unless a specific artifact
is intentionally promoted into a durable knowledge asset.

The repository also uses two adjacent planes that must integrate with, but remain distinct from,
DocOS:

| Adjacent plane              | Canonical implementation here                                                         | Why it stays separate                                                   |
| --------------------------- | ------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| Work-tracking control plane | repo-local `control_plane` with GitLab projection and optional compatibility trackers | owns execution state, review flow, ownership, and delivery coordination |
| Run plane                   | Docker-first runtime, workers, CI, and command execution                              | owns executable realization and runtime proof                           |

DocOS links these planes through contracts and discoverability; it does not replace them.

---

## Quantitative Private Fund Domain Mapping

This repository no longer treats a fixed seat matrix as architecture truth.

The reusable collaboration kernel is:

- `1` human for incentive, boundary conditions, and final exception authority,
- `1` coordinator for subject resolution and transition slicing,
- `N` dynamic workers for worktree-bounded execution.

Role labels such as `spec`, `design`, `build`, `verify`, `ship`, `knowledge`, `guard`, and `run`
remain useful, but they are routing labels rather than fixed seats or license counts.

### Domain Principle

`Tech`, `Data`, `Research`, `ML`, and `Trade` are scenario domains. They change which labels are
activated for a transition, not the collaboration kernel itself.

### Quant-Specific Interpretation

Within this repository, those labels map as follows when the change belongs to a quantitative
private fund domain:

- `spec`: strategy/data/risk intent, acceptance semantics, scope contract
- `design`: studies/system/dataflow/execution design and boundary decisions
- `build`: code, pipeline, adapters, model plumbing, execution logic implementation
- `verify`: backtest checks, regression, data quality checks, reproducibility, offline evaluation
- `ship`: MR/pipeline/release/promotion linkage
- `knowledge`: runbooks, research notes, data dictionaries, model cards, strategy documentation
- `guard`: model risk, data governance, strategy risk, policy/compliance, trade-risk acceptance
- `run`: runtime health, paper/live evidence, latency/slippage/runtime proof, operational evidence

This mapping is intentionally domain-aware without turning domain names into a second org chart.

---

## What Counts as Fully Sedimented

A documentation decision or operating rule is considered sedimented only when all of the following
are true:

1. it exists in a canonical Markdown document,
1. it is indexed from the relevant reference surface,
1. it is registered in the documentation registry when the registry governs that area,
1. it is discoverable from generated documentation views,
1. its boundary relative to blueprint, runbook, and OpenSpec material is explicit.
1. its boundary relative to work-tracking control-plane state and Docker/runtime evidence is
   explicit.
1. its role in the sedimentation loop is explicit: rough, shaped, canonical, derived, or retired.

For this repository, the DocOS core now meets that bar through the relationship among:

- [Documentation Operating Model](documentation-operating-model.md),
- [Documentation System Adoption Contract](documentation-system-adoption.md),
- [BP-003: DocOS Design](../../operations/blueprint/bp-003-docos-design.md),
- [Spec Workflow](spec-workflow.md), and
- [`rules/agents/agents.md`](../../../rules/agents/agents.md).

---

## What Is Not Canonical DocOS Contract

The following are important, but they are **not** the canonical DocOS operating contract:

- rollout scripts and automation entrypoints,
- generated views such as `docs/_generated/*`,
- blueprint-only migration sequencing,
- archived planning material,
- OpenSpec change folders used for implementation history.

They remain part of the broader governed system, but they do not replace the canonical contract.

---

## Required Consistency Rules

Any future DocOS or documentation-governance change in this repository must preserve these rules:

1. do not reintroduce an ad-hoc parallel DocOS definition outside the canonical set,
1. do not add a document type, directory, registry, or lifecycle state when relation metadata or a
   generated view is enough,
1. do not let blueprint content silently become the only source of truth,
1. do not centralize co-located documentation purely for cosmetic directory cleanup,
1. do not expand custom control-plane logic where mature tooling already solves the problem,
1. do not break Agent stable entrypaths without updating the declared authority surface,
1. do not let repository scripts become the only home of reusable DocOS logic,
1. do not mix OpenSpec truth, work-tracking truth, and runtime truth into a single pseudo-SSOT.

The practical review test is:

| Principle | Review question                                                                 |
| --------- | ------------------------------------------------------------------------------- |
| SSOT      | Which surface wins if this content disagrees with another surface?              |
| MECE      | Does this surface own one job, or is it mixing authority, evidence, and view?   |
| DRY       | Is repeated content generated or linked back to authority instead of re-owned?  |
| Extension | Can future rough knowledge mature by changing relation/state without a new box? |

---

## Operational Use

Use the canonical set in the following way:

1. read [Documentation Operating Model](documentation-operating-model.md) for the general mechanism,
1. read this document for the repository adoption contract,
1. read [BP-003: DocOS Design](../../operations/blueprint/bp-003-docos-design.md) for restructuring
   and migration logic,
1. read [Spec Workflow](spec-workflow.md) when a change affects specs/change lifecycle,
1. read [`rules/agents/agents.md`](../../../rules/agents/agents.md) when the consumer is an Agent or
   an Agent-integrated workflow,
1. read the repository governance / work-tracking control-plane material when the change crosses
   control-plane, GitLab, or delivery-state boundaries,
1. read Docker/runtime operation material when the change affects executable validation or worker
   behavior.

That separation keeps the system reusable, explicit, and maintainable.
