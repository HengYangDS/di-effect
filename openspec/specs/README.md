# Specs

Domain specifications organized by bounded context. Each domain has exactly one `spec.md`.

## Structure

```
openspec/specs/
├── config.yaml          # ← Project config (parent directory)
├── README.md            # This file
├── template.md          # Domain spec template
├── governance/spec.md   # Repository governance contracts
├── architecture/spec.md # Core architecture constraints
├── quality/spec.md      # Quality tooling baseline
└── agentic/spec.md      # Agent collaboration protocols
```

## Domain Spec Format

Domain specs use the official OpenSpec **Requirements/Scenarios** format:

```markdown
# <Domain> Specification

## Purpose
High-level description of the domain.

## Requirements

### Requirement: <Name>
The system MUST/SHALL <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <expected result>
```

See `template.md` for the full template.

## How Specs Evolve

Specs change through the **delta spec** mechanism in change folders:

1. A change at `openspec/changes/<slug>/specs/<domain>/spec.md` proposes
   ADDED, MODIFIED, or REMOVED requirements.
2. On archive (`openspec archive <slug>` or `/opsx:archive`), deltas merge
   into the main spec here.
3. Implementation status stays in the change-local `tasks.md`; specs themselves do
   not carry `active/` or `archive/` state.

There is no `active/` or `archive/` split under `openspec/specs/`. Current truth
lives directly at `openspec/specs/<domain>/spec.md`; historical state is preserved
by archived changes under `openspec/changes/archive/`.

Direct edits to domain specs are allowed for minor corrections but should
generally go through a change folder for traceability.

## Validation

Domain specs are validated by `check_spec_deltas` for:
- `## Purpose` section present
- `## Requirements` section present
- At least one `### Requirement:` entry
- Requirement text uses `MUST` or `SHALL`
- At least one `#### Scenario:` entry

## Configuration

The project-level `openspec/config.yaml` provides:
- Default schema for new changes affecting these specs
- Context and rules injected into AI-driven spec generation
- Per-artifact rules for the `specs` artifact type

## Adding a New Domain

1. Create `openspec/specs/<domain>/spec.md` using `template.md`.
2. Register the domain purpose in the spec's `## Purpose` section.
3. Add at least one requirement with a scenario.
4. The `check_spec_deltas` gate will automatically include it in validation.
