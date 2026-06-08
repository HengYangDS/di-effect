# Documentation Operating Model

- **Status**: Active
- **Last Updated**: 2026-06-09
- **Reference map**: [Docs Index](../../README.md)
- **Back**: [Docs Index](../../README.md)

## Purpose

Define a reusable documentation operating model for repositories that are:

1. docs-as-code,
1. Agent-assisted or Agent-generated,
1. physically distributed across multiple repo zones, and
1. expected to remain machine-governable over time.

This document is intentionally general. It defines a portable mechanism rather than a one-off layout
for this repository. Repository-specific migration details belong in implementation blueprints and
rollout plans.

---

## First Principles

A documentation system is a knowledge sedimentation system. Its job is not to store every sentence
near a preferred folder shape; its job is to turn rough observation into current authority, preserve
the evidence that explains why authority changed, and keep every reader on the shortest path from a
question to the owning truth.

DocOS therefore exists for four outcomes:

1. **compress judgment**: current truth should be smaller and sharper than the history that produced
   it,
1. **route action**: a reader should know which surface can guide action and which surface is only
   evidence,
1. **preserve memory**: discarded alternatives and historical packets should remain searchable
   without pretending to be current,
1. **govern evolution**: rough notes should have legal homes and explicit promotion paths.

The entity budget follows the same rule as the rest of the repository: add a new document type,
directory, registry, or lifecycle state only when the existing Subject, Role, State, and Relation
axes cannot express the distinction without ambiguity. If an idea can be represented as metadata,
relation, generated view, or OpenSpec change state, it should not become a new entity.

---

## Canonical Successors

Every durable documentation system has to satisfy five constraints at the same time:

1. **Truth**: the authoritative source for a fact must be unambiguous.
1. **Locality**: documents that explain an asset should stay close to the asset when proximity is
   operationally useful.
1. **Navigability**: both humans and Agents must be able to discover the correct document without
   guessing hidden structure.
1. **Operability**: documentation must participate in normal engineering workflows: change review,
   CI, validation, ownership, and archive.
1. **Machine-readability**: documents must be classifiable and checkable as structured assets, not
   only as prose blobs.

If any one of these constraints is ignored, documentation decays into either a pile of duplicated
Markdown, a portal with broken authority, or a set of machine-hostile files that humans can read but
automation cannot govern.

---

## Audience Model

DocOS serves four first-class audiences. They share one authority graph but need different entry
paths.

| Audience                  | Primary need                              | Failure mode if ignored                                            |
| ------------------------- | ----------------------------------------- | ------------------------------------------------------------------ |
| Human learners            | understand the repository progressively   | portal pages become dense indexes with no learning path            |
| Contributors              | change the correct authority safely       | edits land in convenient prose instead of the owning contract      |
| Operators and maintainers | recover, audit, and validate current work | runbooks drift from policy gates and generated evidence            |
| Agents                    | resolve authority without guessing        | agents follow stale aliases, prose portals, or historical evidence |

The experience layer may branch by audience, but the control layer must not. Audience-specific pages
are views over the same registry, stable paths, subject authority relations, and generated
manifests.

---

## Notes

This operating model governs **documentation assets**, not only the [`docs/`](../..) directory.

In the general case, governed assets include:

- human-facing prose documents (`.md`, `.rst`, selected `.txt`),
- machine-facing documentation/configuration surfaces (`.yaml`, `.yml`, `.toml`, `.json`),
- co-located READMEs, templates, runbooks, and package guides,
- specification and change artifacts managed by an external spec workflow such as `OpenSpec`, and
- generated indexes, catalogs, manifests, and reports.

Runtime artifacts, temporary outputs, caches, and evidence stores are excluded unless a repository
explicitly promotes them into long-lived knowledge assets.

---

## System Model

The model is split into three planes.

| Plane            | Responsibility                                               | Typical tools                                                                                                                                                                                                                                                                           |
| ---------------- | ------------------------------------------------------------ | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Storage plane    | Persist documentation close to its natural consumer boundary | repo directories such as [`docs/`](../../README.md), [`rules/`](../../../rules/README.md), [`skills/`](../../../skills/README.md), [`packages/`](../../../packages), [`examples/`](../../../examples/README.md), [`tools/`](../../../tools/README.md), [`openspec/`](../../../openspec) |
| Control plane    | Classify, validate, index, and protect document assets       | registry, taxonomy, contracts, stable paths, ownership, manifests                                                                                                                                                                                                                       |
| Experience plane | Render and navigate content for humans and automation        | Sphinx/MyST portal, search, landing pages, generated indexes                                                                                                                                                                                                                            |

The key design rule is:

> Logical unification must not require physical centralization.

For repositories that already expose a control-plane / run-plane split, the mapping should stay MECE
instead of creating a parallel DocOS universe:

- the **DocOS storage plane** governs durable knowledge assets,
- the **DocOS control plane** governs classification, validation, indexing, and stable-path
  protection,
- the **repository control plane** governs coordination state, work-tracking provider policy,
  ownership transitions, and promotion rules,
- the **repository run plane** governs Docker jobs, workers, CI steps, and other executable runtime
  surfaces.

DocOS must integrate with those adjacent planes, but it must not absorb them.

---

## Physical Zones

This operating model assumes that repositories naturally contain multiple documentation zones.

| Zone                                       | General role                                         | Why it should often remain separate                   |
| ------------------------------------------ | ---------------------------------------------------- | ----------------------------------------------------- |
| [`docs/`](../../README.md)                 | project-level canonical docs and portal sources      | optimized for human browsing and long-form reference  |
| [`rules/`](../../../rules/README.md)       | operational authority, governance, Agent entrypoints | requires stable direct paths and high-trust semantics |
| [`skills/`](../../../skills/README.md)     | capability-local instructions plus machine docs      | belongs with the packaged capability unit             |
| [`openspec/`](../../../openspec)           | normative specs and change artifacts                 | belongs to the spec workflow, not the doc portal      |
| [`packages/`](../../../packages)           | package-local README and design notes                | best maintained next to code boundaries               |
| [`examples/`](../../../examples/README.md) | example-local narrative and runnable snippets        | keeps explanation and example code together           |
| [`tools/`](../../../tools/README.md)       | tool-local onboarding and operating notes            | best understood next to the tool surface              |

The model is portable because the zone names can change per repository. What matters is that:

1. zones are explicit,
1. zone purpose is documented, and
1. control-plane policy treats zones differently when required.

---

## Design Selection

Three designs were considered for a durable documentation system.

| Design                      | Shape                                                                                             | Judgment                                                                                           |
| --------------------------- | ------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Directory-first IA refactor | move documents into a cleaner Diataxis-style tree                                                 | rejected: treats paths as identity, breaks locality and stable entrypoints                         |
| Lifecycle overlay           | add a separate maturity workflow, workbench, and lifecycle files                                  | rejected: adds entities that duplicate OpenSpec, work tracking, and existing DocOS control objects |
| Subject-authority graph     | reuse the existing control plane and make each document answer Subject, Role, State, and Relation | selected: preserves SSOT, MECE, locality, and DRY while supporting rough-to-canonical evolution    |

The selected model does not add another documentation subsystem. It compresses the existing DocOS
into one invariant:

> Every governed document belongs to one Subject; each Subject has one current authority chain; all
> other documents are derived, procedural, evidentiary, draft, or historical relations to that
> chain.

This lets rough knowledge exist without polluting current truth. Draft change intent belongs in
OpenSpec changes, exploratory knowledge belongs in studies, local implementation knowledge belongs
near the owning package/tool/skill, and recoverable execution knowledge belongs in operations or the
narrow planning surfaces that still serve execution. Promotion happens by changing relation and
authority, not by inventing a new storage area.

---

## Sedimentation Loop

Knowledge should move through a reversible, low-ceremony loop:

| Stage    | Meaning                                    | Legal home                                           | Promotion signal                                |
| -------- | ------------------------------------------ | ---------------------------------------------------- | ----------------------------------------------- |
| Observe  | raw finding, question, trace, or candidate | study, dossier, OpenSpec proposal, local owner notes | repeated usefulness or required decision        |
| Shape    | bounded explanation or change intent       | OpenSpec design/tasks, blueprint, package note       | accepted requirement, decision, or runbook need |
| Canonize | current authority for a governed subject   | live spec, ADR/DEC, guide, operation, registry       | registry relation marks canonical authority     |
| Project  | navigable or machine-readable view         | portal, collection, catalog, agent manifest          | generated or explicitly derived from authority  |
| Retire   | no longer guides current action            | archive, superseded decision, historical planning    | replacement authority or expiration evidence    |

The loop is relation-first. A rough document does not need a new physical area to mature; it needs
the correct relation to current authority. A mature document does not become safer by being copied
into a portal; it becomes safer when its authority is explicit and every view derives from it.

---

## Logical Information Model

Every documentation asset should have three identities.

1. **Physical identity**: the real path in the repository.
1. **Logical identity**: domain, document type, audience, and knowledge class.
1. **Governance identity**: owner, lifecycle state, validation profile, and path stability.

Those identities reduce to four MECE questions:

| Axis       | Question                           | Existing control-plane expression                                                 |
| ---------- | ---------------------------------- | --------------------------------------------------------------------------------- |
| `Subject`  | What governed thing is this about? | `logical_domain`, owner, path-local subject, and future `subject`                 |
| `Role`     | What job does this document do?    | `type`, `knowledge_class`, and `authority`                                        |
| `State`    | Can this guide current action?     | `authority`, `portal`, archive placement, and explicit `status` when present      |
| `Relation` | How does it connect to truth?      | `source_of_truth`, decision supersession, generated provenance, and evidence refs |

`View` is deliberately not a first-principles axis. Role pages, collections, portal pages, generated
toctrees, and agent manifests are derived views over the four axes above.

Recommended portable fields:

| Field             | Meaning                                                                                    |
| ----------------- | ------------------------------------------------------------------------------------------ |
| `doc_id`          | stable identifier for catalog and reports                                                  |
| `path`            | canonical repo-relative path; storage coordinate, not identity                             |
| `zone`            | physical zone                                                                              |
| `logical_domain`  | coarse subject grouping used by the portal                                                 |
| `subject`         | governed subject when the repository needs a finer identity than `logical_domain`          |
| `doc_type`        | tutorial / how-to / reference / explanation / checklist / policy / spec / report           |
| `knowledge_class` | normative / procedural / descriptive / archival role                                       |
| `audience`        | human / agent / both                                                                       |
| `authority`       | canonical / derived / historical                                                           |
| `status`          | draft / active / superseded / archived / generated when the state cannot be derived safely |
| `owner`           | accountable maintainer                                                                     |
| `stable_path`     | whether rename/move requires compatibility handling                                        |
| `canonical_for`   | subject or surface for which this document is current authority                            |
| `derived_from`    | authority surface or generator input for derived views                                     |
| `supersedes`      | older document or decision replaced by this document                                       |
| `superseded_by`   | current authority replacing this document                                                  |
| `evidence_refs`   | proof, Chronicle, report, or decision refs that justify currentness                        |

This information model is intentionally tool-agnostic and can be implemented in TOML, YAML, JSON, or
a database-backed catalog if a larger platform is justified.

---

## Flexibility And Extension

Knowledge systems must accept rough beginnings. The model is flexible because maturity is expressed
as relation and state before it becomes physical structure. A document can start as a study, plan,
OpenSpec proposal, or local owner note, then become a guide, operation, decision, or generated view
when its role is proven.

Use this extension order:

1. add or repair links to the owner surface;
1. add registry relation fields such as `canonical_for`, `derived_from`, or `superseded_by`;
1. add a generated or portal view when many readers need the same route;
1. add a new document only when existing owner wording cannot remain local;
1. add a new directory, lifecycle state, or control object only when the existing Subject, Role,
   State, and Relation axes cannot classify the distinction without ambiguity.

This preserves creative refactoring space without increasing entity count prematurely. The system
can absorb a rough note at capture time and converge it to one current authority once the owner and
promotion path are declared.

---

## Recommended Tool Boundaries

Use mature tools where they already solve a class of problems well.

| Concern               | Preferred tool class               | Role in the model                                    |
| --------------------- | ---------------------------------- | ---------------------------------------------------- |
| Spec/change lifecycle | `OpenSpec`                         | proposal, delta specs, design, tasks, archive        |
| Human-facing portal   | `Sphinx + MyST`                    | rendering, cross-references, API docs, landing pages |
| Prose quality         | `Vale`                             | terminology, style, voice, forbidden phrasing        |
| Markdown structure    | `markdownlint-cli2`                | heading, spacing, list, duplication, layout rules    |
| Link validation       | `Lychee`                           | internal/external link integrity                     |
| Machine-doc policy    | `Spectral`                         | YAML/JSON/TOML rule enforcement                      |
| Structural validation | `JSON Schema` / `check-jsonschema` | strict schema conformance for machine docs           |

The control plane should be the **thin glue** between these tools, not a custom replacement for
them.

---

## SSOT, MECE, And DRY Tests

The model is acceptable only when it passes three local tests.

| Test | Question                                                                 | Passing shape                                                               |
| ---- | ------------------------------------------------------------------------ | --------------------------------------------------------------------------- |
| SSOT | If two surfaces disagree, which one wins?                                | one owner surface is named; the other surface is a derived view or evidence |
| MECE | Does each surface own one distinct job without stealing another job?     | Subject, Role, State, and Relation classify the surface without overlap     |
| DRY  | Is repeated text carrying authority, or only helping navigation/readers? | authority is written once; repeated views link back or are generated        |

When a change fails one of these tests, prefer relation repair over a new artifact. Add a new
artifact only when removing it would make ownership, lifecycle, or reader routing less explicit.

---

## Minimal Custom Control Plane

To stay portable and avoid rebuilding a platform, only a small repo-specific layer should be custom.

Recommended portable control objects:

- [`registry.toml`](../../_meta/registry.toml): catalog of governed document assets,
- [`taxonomy.toml`](../../_meta/taxonomy.toml): zone and logical-domain classification rules,
- [`contracts.toml`](../../_meta/contracts.toml): validation profiles and required metadata,
- [`stable_paths.toml`](../../_meta/stable_paths.toml): paths that must not break consumers,
- [`ownership.toml`](../../_meta/ownership.toml): maintainer and review cadence information,
- [`collections.toml`](../../_meta/collections.toml): human-facing portal groupings,
- [`catalog.json`](../../_meta/catalog.json): generated machine-consumable catalog,
- [`agent_manifest.json`](../../_meta/agent_manifest.json): generated Agent-focused index.

The generated outputs should be reproducible from source-controlled inputs.

To keep the design reusable across repositories, these control objects should normally live in a
package-level library layer, while repository scripts remain thin orchestration entrypoints.
Portable logic belongs in reusable modules; repository-specific rollout sequencing belongs in
scripts, runbooks, or blueprints.

Recommended MECE module split for a reusable implementation package:

| Module slice             | Responsibility                                                    | Must not absorb                                |
| ------------------------ | ----------------------------------------------------------------- | ---------------------------------------------- |
| path model               | zone resolution, stable path helpers, path normalization          | rendering, lint execution                      |
| catalog model            | registry/taxonomy/collections/ownership loading and normalization | runtime state, portal theme logic              |
| validation orchestration | contract/profile selection, schema dispatch, check grouping       | individual third-party linter reimplementation |
| rollout planning         | batch defaults, batch selection, report path planning             | command execution itself                       |
| integration contracts    | OpenSpec, work-tracking, runtime boundary contracts               | provider-specific business workflows           |

This keeps the package layer high-cohesion and low-coupling while making the model portable to other
repositories.

---

## Agent Contract

For Agent-heavy repositories, documentation is not only a human publishing problem.

An Agent-ready documentation system must provide:

1. **stable entrypoints** for required reading,
1. **authority order** for resolving conflicts,
1. **machine-doc mapping** for YAML/TOML/JSON surfaces,
1. **non-guessable discovery** through a generated manifest or catalog, and
1. **real-path compatibility**, not only portal redirects.

The practical rule is:

> Humans may follow redirects; Agents should depend on declared stable paths and manifests.

Redirect metadata remains useful only while it resolves an old path to an existing current or
historical owner surface. A redirect row that points at a missing target is not compatibility; it is
stale navigation debt. Prune or retarget those rows during docs lifecycle cleanup. Do not delete the
redirect mechanism itself while registry synchronization, semantic link normalization, content
checks, and governance checks still consume it.

---

## OpenSpec Integration Contract

`OpenSpec` is the normative change-management layer, not the whole documentation system.

Portable rule set:

1. active changes must contain `proposal.md`,
1. active changes should contain `tasks.md` as the implementation checklist,
1. architecture-affecting or cross-boundary changes should contain `design.md`,
1. delta specs must remain authoritative for behavioral change,
1. archive only after tasks are complete and verification evidence exists.

This lets a general DocOS consume spec artifacts without reimplementing spec lifecycle logic.

When a repository also uses a local-first coordination runtime plus GitLab projection, a complete
operating model should separate concerns as follows:

1. **OpenSpec** owns engineering-change intent, delta specs, design, tasks, verification, and
   archive evidence.
1. **DocOS** owns documentation classification, discoverability, canonical paths, and reusable
   documentation governance contracts.
1. **Local worktree coordination + GitLab** own operational work slicing, review flow, ownership
   transitions, and execution status.
1. **Docker/CI/runtime surfaces** own executable validation and runtime realization evidence.

The integration rule is therefore:

> OpenSpec describes the change, DocOS classifies the knowledge surface, the control plane tracks
> delivery, and the run plane proves execution.

That separation preserves SSOT, DRY, and SOLID boundaries.

---

## Validation Strategy

The validation model should be layered.

1. **Format and style**: Markdown, prose, whitespace, headings.
1. **Link and renderability**: buildability, anchors, cross-links.
1. **Catalog completeness**: every governed asset appears in the registry.
1. **Contract completeness**: required metadata exists for each validation class.
1. **Schema validity**: machine docs match declared schemas.
1. **Path stability**: protected entrypoints are not broken.
1. **Spec completeness**: change artifacts satisfy OpenSpec contract.
1. **Public-surface correctness**: examples and commands target canonical supported surfaces, not
   obsolete facades, implicit forwarding-only public surfaces, or residue.
1. **Active-surface currentness**: active documents point to live owner surfaces; historical,
   umbrella, or migration aliases are allowed only where a repository explicitly treats them as
   historical records.

The general mechanism is reusable across repositories even if individual file paths differ.

In repositories with a formal control plane, validation should also record which layer owns the
failure:

- DocOS contract/catalog failure,
- OpenSpec artifact completeness failure,
- work-tracking/control-plane policy failure,
- runtime/Docker execution failure.

This ownership split prevents a single tooling package from turning into an undifferentiated
"tooling bucket".

---

## Canonical Physical Strategy

A reusable repository pattern is:

1. preserve top-level zones that represent real consumer boundaries,
1. reorganize *inside* each zone for strong local logic,
1. unify discovery through the catalog instead of by forcing one mega-tree,
1. let the portal present logical domains while the repo preserves operational locality.

This is the portable answer to the false binary of either:

- chaotic distributed docs, or
- one giant [`docs/`](../..) directory.

---

## Adoption Sequence

Repositories should generally adopt the model in this order:

1. inventory assets,
1. declare zones and taxonomy,
1. freeze stable paths,
1. generate registry and Agent manifest,
1. wire mature tools into CI,
1. only then refactor physical layout inside each zone.

This sequence prevents governance regressions during restructuring.

---

## Repository-Specific Instantiation

This repository should treat this document as the **general mechanism** and keep implementation
details, migration batches, and rollout specifics in blueprint and rollout documents.

The repository-specific adoption contract is tracked in
[`documentation-system-adoption.md`](documentation-system-adoption.md).

In other words:

- this document defines the reusable model,
- [Documentation System Adoption Contract](documentation-system-adoption.md) defines the
  project-level canonical adoption set,
- `OpenSpec` defines the change workflow,
- blueprint documents define local migration order,
- runbooks define executable commands.

---

## Final Principle

The best documentation operating model is not the one that centralizes everything. It is the one
that makes distributed documentation assets:

1. authoritative,
1. discoverable,
1. governable,
1. machine-readable, and
1. evolvable without breaking humans or Agents.

That is the portable mechanism. Directory layout and tool choices are instantiations of this
mechanism, not the mechanism itself.
