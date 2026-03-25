# Specs

Capability specifications are organized as current-truth behavioral surfaces. Each
live top-level capability owns exactly one normative `spec.md` and may carry an
optional sibling `design.md` boundary map.

---

## Structure

```text
openspec/specs/
├── README.md                  # This file
├── template.md                # Capability spec template
├── governance/
│   ├── spec.md                # Current truth requirements
│   └── design.md              # Boundary map, split/merge scorecard (optional)
├── architecture/
│   ├── spec.md
│   └── design.md
├── quality/
│   ├── spec.md
│   └── design.md
└── agentic/
    ├── spec.md
    └── design.md
```

---

## Official Baseline

- Current truth lives only at `openspec/specs/<capability>/spec.md`.
- There is no `active/` or `archive/` split under `openspec/specs/`.
- Active and archived state belong to change folders under `openspec/changes/`.
- Official OpenSpec treats `design.md` as optional and non-normative. In this repository,
  each live capability MUST also publish a sibling `design.md` boundary doc as the
  machine-checked repo-local routing registry. It records boundary ownership, exclusions,
  sub-capability routing, and split or merge scorecards without changing official
  lifecycle semantics.
- Official OpenSpec CLI and generated local bridges define artifact lifecycle semantics.
  Repo-local docs and checks may add policy, compatibility, or migration help, but must
  not redefine locations, states, or archive behavior.

---

## Two-Level Taxonomy

This repository keeps taxonomy at two levels:

- **Top-level capability**: the stable current-truth file boundary under
  `openspec/specs/<capability>/spec.md`.
- **Sub-capability**: the finer-grained routing unit used to keep the taxonomy MECE
  without exploding top-level folders.

Every live requirement is assigned to exactly one sub-capability first, then rolled up
to exactly one parent top-level capability. Cross-capability effects are recorded in the
change proposal, design, tests, or tasks as secondary impacts; they are not duplicated as
multiple live owners.

Sub-capability is the mandatory routing granularity for active changes in this
repository. Top-level capability remains the live `spec.md` merge boundary; it is not
the only unit of classification.
Historical aliases published in a live boundary doc are advisory only for derived
routing evidence; they never make a deprecated label valid for a new active `via=`
proposal route.

---

## Live Capability Map

The table below is a derived projection of the live capability boundary docs under
`openspec/specs/<capability>/design.md`. Edit those boundary docs first, then refresh this
block with `python -m scripts.maintenance.update_openspec_taxonomy_overview`.

<!-- BEGIN GENERATED: openspec-taxonomy-overview -->
| Capability | Primary Invariant | Routing Question | Owned Sub-capabilities |
| --- | --- | --- | --- |
| `agentic` | `agentic` answers questions about runtime orchestration: who coordinates work, how provider adapters stay isolated, how MCP bridges behave at runtime, and when an agentic system is ready to operate. | Use `agentic` when the main rule is about control-plane coordination, provider boundaries, MCP bridge behavior, runtime readiness, or schedule-maintenance semantics. | `control-plane-coordination`, `provider-boundaries`, `mcp-bridge-contracts`, `runtime-readiness`, `schedule-maintenance` |
| `architecture` | `architecture` answers questions about compile-time shape: what may depend on what, which packages remain isolated, how the system is modeled, and which runtime-loading escape hatches are allowed to protect static boundaries. | Use `architecture` when the main rule is about static dependency direction, package shape, architecture modeling, or approved boundary-sensitive loading patterns. | `layer-direction`, `package-isolation`, `architecture-modeling`, `runtime-boundary-loading` |
| `governance` | `governance` answers questions about who owns truth, lifecycle, and repository-level policy. It does not own static code structure, executable proof lanes, or runtime orchestration behavior. | Use `governance` when the primary rule is about change lifecycle, capability ownership, live routing registries, official OpenSpec surface reuse, tracked defaults policy, or document lifecycle. | `change-lifecycle`, `taxonomy-governance`, `official-surface-reuse`, `defaults-governance`, `document-lifecycle` |
| `quality` | `quality` answers questions about executable proof: which evidence must exist, which lanes must run, and how validation proves that a change is safe and complete. | Use `quality` when the main rule is about tests, lint, builds, repository-local OpenSpec validation, gate execution, or evidence thresholds. | `proof-baseline`, `proof-lane-execution`, `openspec-validation`, `evidence-thresholds` |
<!-- END GENERATED: openspec-taxonomy-overview -->

---

## Routing Algorithm

1. State the **primary invariant** being changed.
1. Choose the one **sub-capability** whose failure mode best matches that invariant.
1. Verify that the chosen sub-capability exists in the live parent capability boundary
   doc at `openspec/specs/<capability>/design.md`.
1. If the work spans more than one independent primary invariant, split it into separate
   changes or separately classified change units before implementation.
1. Roll the requirement up to the sub-capability's **parent top-level capability**.
1. Encode that routing in the active change proposal with structured metadata:
   `primary invariant=<...>` and, for modified capabilities, `via=<sub-capability>`.
1. Record any other affected areas as **secondary impacts** in proposal, design, tests, or tasks.
1. If no existing sub-capability owns the invariant cleanly, run the **split scorecard**
   before creating a new top-level capability.

This is the practical MECE rule for dynamic change load: one primary invariant, one
sub-capability, one live owner.

---

## Boundary Doc Contract

Each live `openspec/specs/<capability>/design.md` boundary doc is repo-local current
routing metadata and MUST:

- include `Role`, `Primary Invariant`, `Routing Question`, `Sub-capability Registry`,
  `Excludes`, `Promotion Guidance`, and `Merge Guidance` sections;
- declare every live sub-capability owned by that capability in the registry table;
- keep the first `Sub-capability` column canonical and globally unique across all live
  capability boundary docs; and
- treat any optional `Historical Aliases` column as historical-only advisory metadata
  for derived routing evidence, with each alias resolving to exactly one canonical live
  sub-capability and never colliding with another live canonical or historical label.
- avoid sharing a sub-capability label with any other live capability.

These docs remain non-normative. `spec.md` is still the only normative requirements file.

---

## Dynamic MECE Maintenance

The repository keeps the taxonomy effective under ongoing change load by combining five
loops:

- authoring: proposals route every modified capability through a registered `via=` label;
- scoping: work with more than one independent primary invariant is split before apply;
- validation: repo-local OpenSpec checks verify boundary-doc structure, live sub-capability
  uniqueness, proposal-to-registry resolution, historical-alias uniqueness, and published
  overview sync; and
- telemetry: derived routing-signal evidence summarizes active or archived route history,
  normalizes archived aliases through live boundary docs, and keeps missing `via=`
  metadata explicit so split or merge reviews use tracked signals instead of anecdotal
  recall; and
- promotion: new top-level capabilities are created only after the split scorecard passes.

---

## Split Scorecard

Promote a sub-capability into a new top-level capability only when it has:

- an independent invariant that is no longer just a special case of its parent;
- an independent proof surface or gate lane;
- an independent owner or materially separate change cadence;
- and at least one of:
  - a separate external interface or consumer contract;
  - a separate failure mode, migration path, or rollback story.

The first three are mandatory. The final bullet is a differentiator. If this bar is not
met, keep the concern as a sub-capability inside its parent.

---

## Merge Scorecard

Keep or merge a concern inside an existing capability when any of the following remain true:

- the same proof lane still verifies it together with the parent;
- the same owner and cadence still change it together with the parent;
- it has no distinct public contract or migration story;
- a split would mostly mirror package names, team structure, or temporary project scope.

---

## Anti-Patterns

- Splitting capabilities to mirror package names, directories, or current teams.
- Creating top-level capabilities for temporary migrations or projects.
- Duplicating the same live requirement across multiple capabilities.
- Encoding `active/` or `archive/` state under `openspec/specs/`.
- Treating historical alias metadata as valid active `via=` labels.
- Treating repo-local validators as an alternate OpenSpec dialect.

---

## Capability Spec Format

Capability specs use the official OpenSpec **Requirements/Scenarios** format:

```markdown
# <Capability> Specification

---

## Purpose
High-level description of the capability.

---

## Requirements

### Requirement: <Name>
The system MUST/SHALL <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <expected result>
```

See `template.md` for the full template.

---

## How Specs Evolve

Specs change through the **delta spec** mechanism in change folders:

1. A change at `openspec/changes/<slug>/specs/<capability>/spec.md` proposes
   ADDED, MODIFIED, REMOVED, or RENAMED requirements.
1. On archive (`openspec archive <slug>` or `/opsx:archive`), deltas merge
   into the main spec here.
1. Implementation status stays in the change-local `tasks.md`; specs themselves do
   not carry `active/` or `archive/` state.

Direct edits to live capability specs are allowed for minor corrections but should
generally go through a change folder for traceability.

---

## Validation

Use official validation first:

- `openspec validate --specs`

Repository-local checks may add policy on top of that. Live capability specs are also
validated by `check_spec_deltas` for:

- `## Purpose` section present
- `## Requirements` section present
- At least one `### Requirement:` entry
- Requirement text uses `MUST` or `SHALL`
- At least one `#### Scenario:` entry

---

## Configuration

The project-level `openspec/config.yaml` provides:

- Default schema (`di-effect-spec-driven`) for new changes affecting these specs
- Context and rules injected into AI-driven spec generation
- Per-artifact rules for the `specs` artifact type

---

## Adding a New Capability

1. Prove that no existing sub-capability can own the primary invariant.
1. Pass the split scorecard.
1. Add the capability to a proposal under `### New Capabilities`.
1. Create `openspec/changes/<slug>/specs/<capability>/spec.md` using `template.md`.
1. Add `design.md` to the change with the split evidence and boundary map.
1. Archive the change to materialize `openspec/specs/<capability>/spec.md`.
