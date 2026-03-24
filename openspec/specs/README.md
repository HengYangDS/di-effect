# Specs

Capability specifications are organized as current-truth behavioral surfaces. Each
live top-level capability owns exactly one normative `spec.md` and may carry an
optional sibling `design.md` boundary map.

______________________________________________________________________

## Structure

````text
openspec/specs/
├── README.md                  # This file
├── template.md                # Capability spec template
├── governance/
│   ├── spec.md                # Current truth requirements
│   └── design.md              # Boundary map, split/merge triggers (optional)
├── architecture/
│   ├── spec.md
│   └── design.md
├── quality/
│   ├── spec.md
│   └── design.md
└── agentic/
    ├── spec.md
    └── design.md
```text

---

## Live Capability Map

| Capability     | Current Truth                         | Boundary Focus                                                 | Candidate Sub-capabilities                                         | Promote to top-level when                                                     |
| -------------- | ------------------------------------- | -------------------------------------------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------- |
| `governance`   | `openspec/specs/governance/spec.md`   | OpenSpec process, archive authority, taxonomy governance       | `spec-process`, `doc-governance`, `tracked-defaults`               | the concern gains independent requirements, proof surface, and change cadence |
| `architecture` | `openspec/specs/architecture/spec.md` | layer boundaries, package isolation, modeling, runtime loading | `layer-boundaries`, `architecture-modeling`                        | modeling or loading rules start changing independently of the layer contract  |
| `quality`      | `openspec/specs/quality/spec.md`      | quality gates, OpenSpec validators, hook execution             | `quality-baseline`, `openspec-validation`, `hook-execution`        | the concern needs independent tests, owners, or release cadence               |
| `agentic`      | `openspec/specs/agentic/spec.md`      | coordination, MCP bridges, runtime doctor, schedule semantics  | `control-plane-coordination`, `bridge-contracts`, `runtime-health` | coordination and runtime concerns stop changing together                      |

---

## Capability Rules

- Current truth lives only at `openspec/specs/<capability>/spec.md`.
- There is no `active/` or `archive/` split under `openspec/specs/`.
- `design.md` is optional and non-normative; it documents boundary ownership, exclusions,
  candidate sub-capabilities, and split/merge triggers.
- A new top-level capability SHOULD be introduced only when a concern has all three:
  independent normative requirements, a distinct verification surface, and a separable
  change cadence or owner.
- Do not create a new capability merely to mirror package names or temporary implementation structure.
- Every live requirement MUST belong to exactly one live capability at a time.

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
```text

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

Live capability specs are validated by `check_spec_deltas` for:

- `## Purpose` section present
- `## Requirements` section present
- At least one `### Requirement:` entry
- Requirement text uses `MUST` or `SHALL`
- At least one `#### Scenario:` entry

---

## Configuration

The project-level `openspec/config.yaml` provides:

- Default schema for new changes affecting these specs
- Context and rules injected into AI-driven spec generation
- Per-artifact rules for the `specs` artifact type

---

## Adding a New Capability

1. Add the capability to a proposal under `### New Capabilities`.
1. Create `openspec/changes/<slug>/specs/<capability>/spec.md` using `template.md`.
1. Add `design.md` to the change if the capability becomes a new top-level live surface.
1. Archive the change to materialize `openspec/specs/<capability>/spec.md`.
````
