# Spec Workflow (OpenSpec)

- **Status**: Active
- **Last Updated**: 2026-03-24
- **Decision**: [`docs/dec/accepted/dec-008-openspec-only-sdd-toolchain.md`](../../dec/accepted/dec-008-openspec-only-sdd-toolchain.md)
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

## Tool Selection

**OpenSpec** is the sole Spec-Driven Development (SDD) tool in this project.

- Official site: [openspec.dev](https://openspec.dev/)
- Official repo: [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec)
- Official docs:
  [getting-started](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md) ·
  [concepts](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md) ·
  [commands](https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md) ·
  [CLI](https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md) ·
  [customization](https://github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md) ·
  [migration guide](https://github.com/Fission-AI/OpenSpec/blob/main/docs/migration-guide.md)

A previously listed competing SDD workflow (DEC-05) was **never used** and has been
**removed** (DEC-08).

______________________________________________________________________

## Scope

- Applies to the repo-local OpenSpec surface under
  [`openspec/specs/`](../../../openspec/specs/README.md) and
  [`openspec/changes/`](../../../openspec/changes/README.md).
- Architecture decisions live in [ADR](../../adr/README.md); tooling and process decisions live in
  [DEC](../../dec/README.md).
- CLI-first is the default path (`openspec` CLI). Slash commands (`/opsx:*`) are the
  AI-assistant-driven bridge.

Boundary notes:

1. OpenSpec official layout:
   [`openspec/specs/`](../../../openspec/specs/README.md) (capability-organized) and
   [`openspec/changes/`](../../../openspec/changes/README.md) (folder-per-change).
1. The OpenSpec root is accepted only through the tracked live surfaces above; do not introduce a
   second spec-delta root.
1. Decisions are **not** part of the OpenSpec surface — they live in [ADR](../../adr/README.md)
   and [DEC](../../dec/README.md).

Execution notes:

1. OpenSpec must be invoked through CLI-first workflow.
1. Official schema and template inspection surfaces (`openspec schema which`,
   `openspec schema validate`, `openspec templates --schema ... --json`) are part of the
   CLI-first workflow when repository-local schemas are involved.
1. MCP/IDE integrations are bridge adapters only, not semantic owners.
1. Repo-local checks
   ([`check_spec_deltas.py`](../../../scripts/checks/check_spec_deltas.py),
   [`check_openspec_change_completeness.py`](../../../scripts/checks/check_openspec_change_completeness.py))
   supplement but do not replace official tooling.
1. Archived route history is interpreted only through
   [`.config/tooling/repo/openspec_history_normalization.toml`](../../../.config/tooling/repo/openspec_history_normalization.toml);
   that policy improves evidence quality but does not change live ownership.

______________________________________________________________________

## Project Configuration

The project uses [`openspec/config.yaml`](../../../openspec/config.yaml) to customize OpenSpec
behavior. This is the official configuration mechanism described in the
[customization docs](https://github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md).

### config.yaml

```yaml
# openspec/config.yaml
schema: di-effect-spec-driven

context: |
  Project: di-effect — a local-first, docs-as-code Python monorepo.
  Tech stack: Python 3.12+, Hatch, Sphinx/MyST, Docker, GitLab CI.
  ...

rules:
  proposal:
    - Lead with why and what changes before deep technical detail.
    - Identify affected capability specs under [`openspec/specs/`](../../../openspec/specs/README.md).
  specs:
    - Use Requirements/Scenarios format (MUST/SHALL + GIVEN/WHEN/THEN).
  design:
    - Required for cross-package, cross-control-plane, or runtime-contract changes.
  tasks:
    - Use checkbox format for trackable implementation steps.
```

**How it works:**

- **`schema`**: Sets the default schema for new changes (avoids `--schema` on every command).
- **`context`**: Injected into ALL artifact generation prompts — AI always sees project conventions.
- **`rules`**: Per-artifact rules injected ONLY when generating that specific artifact type.

### Schema Resolution Order

When OpenSpec needs a schema, it checks in this order:

1. CLI flag: `--schema <name>`
1. Change metadata: `.openspec.yaml` in the change folder
1. Project config: [`openspec/config.yaml`](../../../openspec/config.yaml)
1. Built-in default: `spec-driven`

### Schema Customization

OpenSpec supports custom schemas for teams with unique workflows. Schemas live in
[`openspec/schemas/di-effect-spec-driven/schema.yaml`](../../../openspec/schemas/di-effect-spec-driven/schema.yaml)
and related `openspec/schemas/<name>/` files that are version-controlled with the project.

```bash
# Fork the built-in schema for customization
openspec schema fork spec-driven my-workflow

# Create a new schema from scratch
openspec schema init rapid --artifacts "proposal,tasks"

# Validate a custom schema
openspec schema validate my-workflow

# Check which schema resolves for a change
openspec schema which my-workflow
```

A custom schema defines artifacts, their dependencies, templates, and AI instructions.
See the [customization docs](https://github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md)
for full schema.yaml structure.

This project currently uses the project-local `di-effect-spec-driven` schema under
[`openspec/schemas/di-effect-spec-driven/schema.yaml`](../../../openspec/schemas/di-effect-spec-driven/schema.yaml).
Custom schemas should only be introduced when the built-in
schema is demonstrably insufficient and the repository needs tracked extensions.

______________________________________________________________________

## SDD Full Lifecycle

OpenSpec provides the complete Spec-Driven Development lifecycle:

```text
explore ──► propose ──► apply ──► verify ──► archive
                │
                ▼
        ┌── .openspec.yaml
        ├── proposal.md
        ├── specs/ (delta specs)
        ├── design.md
        └── tasks.md
```

### Shared Skills — Core Profile

The canonical tracked quick path:

```text
openspec-propose ──► openspec-apply-change ──► openspec-archive-change
```

These shared skills are registered under [`skills/README.md`](../../../skills/README.md) and use
the `skills/openspec-*/` family naming pattern. The repository-specific extension layer lives at
[`skills/di-effect-openspec-workflow/SKILL.md`](../../../skills/di-effect-openspec-workflow/SKILL.md).

| Command                | Purpose                                                                                  |
| ---------------------- | ---------------------------------------------------------------------------------------- |
| `/opsx:propose <slug>` | Repo-local scaffold for the change folder plus the artifacts required by this repository |
| `/opsx:apply`          | Implement tasks from the active change                                                   |
| `/opsx:archive`        | Merge deltas into main specs, move change to archive                                     |

### Optional Host Aliases

Agent hosts may expose slash-command aliases such as `/opsx:*`, but those aliases are
wrappers over the tracked shared skills and official CLI. They are not the repository's
source-of-truth interface.

### Shared Skills — Expanded Profile

For more control over artifact creation and verification:

| Command                   | Purpose                                                    |
| ------------------------- | ---------------------------------------------------------- |
| `openspec-explore`        | Research and gather context before proposing               |
| `openspec-propose`        | Create a change and generate apply-ready artifacts         |
| `openspec-apply-change`   | Resume or perform implementation against the active change |
| `openspec-archive-change` | Archive a completed change through the official lifecycle  |

### CLI Reference

Full CLI commands for terminal-driven workflows:

```bash
# Project setup
openspec init                        # Initialize OpenSpec in a project
openspec update                      # Update tools and migrate legacy files

# Change management
openspec new change <slug>           # Create new change folder and .openspec.yaml
openspec new change <slug> --schema <name>  # Use specific schema when creating the folder
openspec list                        # List active changes
openspec show <slug>                 # Show change details and artifact status
openspec validate <slug>             # Validate artifact completeness
openspec archive <slug>              # Archive completed change
openspec instructions proposal --change <slug>  # Show artifact authoring instructions
openspec templates --json            # Show resolved artifact templates for the schema

# Schema management
openspec schema fork <base> <name>   # Fork existing schema for customization
openspec schema init <name>          # Create new schema from scratch
openspec schema validate <name>      # Validate custom schema definition
openspec schema which <name>         # Show schema resolution source
openspec schema which --all          # List all available schemas

# Configuration
openspec config profile              # Manage workflow profiles (core/expanded/custom)
```

Measured against the installed openspec CLI (1.2.0 in this workspace),
`openspec new change <slug>` creates the directory plus `.openspec.yaml`; it does
not create `proposal.md`, `tasks.md`, `design.md`, or delta specs on its own. This
repository treats those as implementation-ready completeness requirements enforced by
`check_openspec_change_completeness`, not as stock CLI bootstrapping behavior.

______________________________________________________________________

## Artifact Model

Each change lives in its own folder under [`openspec/changes/`](../../../openspec/changes/README.md)
(`openspec/changes/<change-name>/`):

| Artifact    | File             | Purpose                                   | Required                          |
| ----------- | ---------------- | ----------------------------------------- | --------------------------------- |
| Metadata    | `.openspec.yaml` | Schema and created date                   | Yes                               |
| Proposal    | `proposal.md`    | Why, what changes, and impact             | Yes                               |
| Tasks       | `tasks.md`       | Implementation checklist with checkboxes  | Yes                               |
| Delta Specs | `specs/**/*.md`  | What's changing — ADDED/MODIFIED/REMOVED  | Required for valid active changes |
| Design      | `design.md`      | How — technical approach and architecture | Conditional                       |

Artifact dependency graph (from the `spec-driven` schema):

```text
proposal (root)
│
├──────────────┐
▼              ▼
specs        design
│              │
└──────┬───────┘
       ▼
     tasks
```

Dependencies are enablers, not gates. You can skip `design` if not needed for the change, but new top-level capabilities and cross-boundary work should include it.

### Change Metadata (.openspec.yaml)

Every change folder must include `.openspec.yaml`:

```yaml
schema: spec-driven
created: 2026-03-21
```

This tells OpenSpec which schema governs the change and when it was created. If the `schema` field
is omitted, resolution falls through to [`openspec/config.yaml`](../../../openspec/config.yaml).

Repository-local note: the metadata file is the only artifact guaranteed by
`openspec new change`. Proposal, tasks, design, and delta spec files are added
afterward through `/opsx:*` flows or manual authoring from the OpenSpec templates.

### Spec Format (Capability Specs)

Capability specs live under [`openspec/specs/README.md`](../../../openspec/specs/README.md) as
`openspec/specs/<capability>/spec.md` and use Requirements/Scenarios:

```markdown
# <Capability> Specification

## Purpose
High-level description of the capability.

## Requirements

### Requirement: <Name>
The system MUST/SHALL <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <expected result>
```

### Delta Spec Format

Delta specs inside change folders use sections to indicate the type of change. `RENAMED Requirements` is valid for name-only changes:

```markdown
# Delta for <Capability>

## ADDED Requirements
### Requirement: <Name>
The system MUST ...
#### Scenario: <Name>
- GIVEN ... - WHEN ... - THEN ...

## MODIFIED Requirements
### Requirement: <Name>
The system SHALL ... (Previously: ...)

## REMOVED Requirements
### Requirement: <Name>
(Deprecated because ...)
```

On archive: ADDED → appended to main spec; MODIFIED → replaces existing; REMOVED → deleted.

### Progressive Rigor

- **Lite spec** (default): Short behavior-first requirements, clear scope/non-goals, a few
  acceptance checks.
- **Full spec** (higher risk): Cross-team changes, API/contract changes, migrations,
  security/privacy concerns.

Most changes should stay in Lite mode.

______________________________________________________________________

## Templates

- [`openspec/specs/template.md`](../../../openspec/specs/template.md) — capability spec structure
  (Requirements/Scenarios).
- [`openspec/changes/template.md`](../../../openspec/changes/template.md) — change folder
  structure, artifact templates, and
  completeness requirements.

______________________________________________________________________

## Validation Gates

### Automated Checks

| Check                                       | What it validates                                                                                                                                                                                             |
| ------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `check_spec_deltas`                         | Code changes include OpenSpec artifacts; capability spec format; delta spec format; change folder completeness and boundary-doc layout                                                                        |
| `check_openspec_change_completeness`        | Active change folders have `.openspec.yaml` + `proposal.md` + `tasks.md` + at least one `specs/<capability>/spec.md`; proposal capability contract is enforced; `design.md` is mandatory for new capabilities |
| `check_active_doc_spec_links`               | Active docs reference only live capability-local `openspec/specs/<capability>/spec.md` surfaces in metadata and prose; retired owner aliases are rejected                                                     |
| `normalize_openspec_archive_layout --check` | Archived changes keep canonical folder naming, synchronized archive tasks, and normalized archive-local references                                                                                            |
| `openspec validate <slug>`                  | Official CLI validation of artifact completeness against schema                                                                                                                                               |

### Validation Rules

- Capability specs must have `## Purpose`, `## Requirements`, `### Requirement:`, and
  `#### Scenario:` sections.
- Requirement text must use `MUST` or `SHALL`; `SHOULD` is too weak for the strict
  OpenSpec validator used in this repository.
- Change folders must have `.openspec.yaml`, `proposal.md`, `tasks.md`, at least one delta spec under `specs/<capability>/spec.md`, and a proposal capability declaration that matches the delta folders.
- `design.md` is required for architecture-affecting, cross-boundary, control-plane,
  or runtime-contract changes.
- Delta specs must use `## ADDED/MODIFIED/REMOVED Requirements` sections.
- `tasks.md` items use checkbox format (`- [ ]` / `- [x]`); `openspec list` reads the checkboxes,
  while any `## Status` block is advisory only.
- If proposal/spec/design scaffolding is already complete, represent that progress with checked
  `Change Preparation` items instead of relying only on the status summary.
- A change stays active under [`openspec/changes/README.md`](../../../openspec/changes/README.md)
  as `openspec/changes/<slug>/` until `openspec archive <slug>` runs; do not represent status by
  adding custom `active/` or `archive/` subfolders.
- [`openspec/specs/README.md`](../../../openspec/specs/README.md) is the accepted source-of-truth
  surface; do not create `active/` or `archive/` subfolders beneath it.
- Active docs that reference OpenSpec current truth must point to concrete live capability paths or
  the explanatory pattern `openspec/specs/<capability>/spec.md`; do not use retired umbrella or
  domain-owner aliases in active surfaces.
- Capability routing stays single-owner: use
  [`.config/tooling/repo/openspec_capability_registry.toml`](../../../.config/tooling/repo/openspec_capability_registry.toml)
  to inspect boundary distinctions, but do not treat it as a second owner layer.
- Do not create a new capability for facet-only variation; only promote a new capability when
  the owner object, primary invariant, or authoritative semantic layer changes.
- Routing-signal evidence distinguishes direct history, tracked historical normalization,
  ambiguous historical buckets, out-of-taxonomy demo history, invalid archived facets, and
  topology-health review cues. Those signals guide human review; they do not auto-rewrite
  the taxonomy.
- Some archived proposals still preserve legacy frontmatter review status (`draft`, `in_review`,
  `accepted`) for historical traceability; archive lifecycle is represented by folder placement and
  `tasks.md` `State: archived`.

### System Boundary Alignment

This workflow stays aligned with the surrounding repository planes:

1. **OpenSpec** owns proposal / delta / design / tasks / archive truth.
1. **DocOS** owns documentation classification, discoverability, stable paths, and governance.
1. **Local worktree coordination + GitLab projection tooling** owns execution slicing, remote
   review, ownership transitions, and delivery coordination.
1. **Docker/CI/runtime tooling** owns executable proof and runtime validation.

That split keeps SSOT boundaries explicit and prevents the spec layer from absorbing
work-tracking or runtime responsibilities.

______________________________________________________________________

## Storage Rules

- Project config: [`openspec/config.yaml`](../../../openspec/config.yaml).
- Capability specs: [`openspec/specs/`](../../../openspec/specs/README.md) and
  `openspec/specs/<capability>/spec.md` (one per live capability).
- Active changes: [`openspec/changes/`](../../../openspec/changes/README.md) and
  `openspec/changes/<slug>/` (folder per change).
- Archived changes: [`openspec/changes/archive/`](../../../openspec/changes/archive/README.md)
  and `openspec/changes/archive/<date-slug>/` only; legacy monthly bucket directories are
  transitional residue and must be cleaned out.
- Custom schemas:
  [`openspec/schemas/di-effect-spec-driven/schema.yaml`](../../../openspec/schemas/di-effect-spec-driven/schema.yaml)
  and related `openspec/schemas/<name>/` surfaces (if needed).
- Decisions: [ADR](../../adr/README.md) (not in the
  [`openspec/specs/`](../../../openspec/specs/README.md) or
  [`openspec/changes/`](../../../openspec/changes/README.md) surfaces).

______________________________________________________________________

## MCP Bridge

The `openspec` MCP server provides bridge access for AI assistants:

| MCP Tool               | Purpose                                         |
| ---------------------- | ----------------------------------------------- |
| `openspec`             | Execute OpenSpec CLI with local-first fallbacks |
| `spec_bridge_status`   | Check toolchain readiness                       |
| `spec_toolchain_probe` | Run full readiness probe                        |

Minimal verification:

```powershell
# OpenSpec CLI reachable
openspec --help

# Repo-local spec delta check reachable
python -m scripts.checks.check_spec_deltas
```

Implementation: [check_spec_deltas.py](../../../scripts/checks/check_spec_deltas.py).

______________________________________________________________________

## References

- [`docs/dec/accepted/dec-008-openspec-only-sdd-toolchain.md`](../../dec/accepted/dec-008-openspec-only-sdd-toolchain.md)
- [`docs/dec/accepted/dec-001-open-spec-governance.md`](../../dec/accepted/dec-001-open-spec-governance.md)
- [`openspec/config.yaml`](../../../openspec/config.yaml)
- [`openspec/specs/README.md`](../../../openspec/specs/README.md)
- [`openspec/changes/README.md`](../../../openspec/changes/README.md)
- [OpenSpec Getting Started](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)
- [OpenSpec Concepts](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md)
- [OpenSpec Commands (OPSX)](https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md)
- [OpenSpec CLI](https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md)
- [OpenSpec Customization](https://github.com/Fission-AI/OpenSpec/blob/main/docs/customization.md)
- [OpenSpec Migration Guide](https://github.com/Fission-AI/OpenSpec/blob/main/docs/migration-guide.md)
