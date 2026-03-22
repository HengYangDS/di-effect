# Spec Workflow (OpenSpec)

- **Status**: Active
- **Last Updated**: 2026-03-22
- **Decision**: `docs/ssot/dec/08_OPENSPEC_ONLY_SDD_TOOLCHAIN.md`
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

---

## Tool Selection

**OpenSpec** is the sole Spec-Driven Development (SDD) tool in this project.

- Official site: [openspec.dev](https://openspec.dev/)
- Official repo: [Fission-AI/OpenSpec](https://github.com/Fission-AI/OpenSpec)
- Official docs:
  [getting-started.md](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)

A previously listed competing SDD workflow (DEC-05) was **never used** and has been **removed** (DEC-08).

---

## Scope

- Applies to repo-local OpenSpec surface under `openspec/`.
- Architecture decisions live in `docs/ssot/adr/` (not in `openspec/`).
- CLI-first is the default path (`openspec` CLI). Slash commands (`/opsx:*`) are the
  AI-assistant-driven bridge.

Boundary notes:

1. OpenSpec official layout: `openspec/specs/` (domain-organized) and `openspec/changes/` (folder-per-change).
1. `openspec/` is the only accepted spec-delta root.
1. Decisions are **not** part of the OpenSpec surface — they live in `docs/ssot/adr/`.

Execution notes:

1. OpenSpec must be invoked through CLI-first workflow.
1. MCP/IDE integrations are bridge adapters only, not semantic owners.
1. Repo-local checks (`check_spec_deltas`) supplement but do not replace official tooling.

---

## SDD Full Lifecycle

OpenSpec provides the complete Spec-Driven Development lifecycle:

```text
explore ──► propose ──► apply ──► verify ──► archive
                │
                ▼
        ┌── proposal.md
        ├── specs/ (delta specs)
        ├── design.md
        └── tasks.md
```

### Default Quick Path (core profile)

```text
/opsx:propose ──► /opsx:apply ──► /opsx:archive
```

### Expanded Path (custom workflow selection)

```text
/opsx:new ──► /opsx:ff or /opsx:continue ──► /opsx:apply ──► /opsx:verify ──► /opsx:archive
```

### CLI Equivalents

```powershell
# Initialize OpenSpec in the project
openspec init

# List active changes
openspec list

# Show change details
openspec show <change-name>

# Validate spec formatting
openspec validate <change-name>

# Check artifact progress
openspec status

# Archive completed change (merges delta specs into main specs)
openspec archive <change-name>
```

---

## Artifact Model

Each change lives in its own folder under `openspec/changes/<change-name>/`:

| Artifact    | File             | Purpose                                             |
| ----------- | ---------------- | --------------------------------------------------- |
| Proposal    | `proposal.md`    | Why and what — captures intent, scope, and approach |
| Delta Specs | `specs/**/*.md`  | What's changing — ADDED/MODIFIED/REMOVED sections   |
| Design      | `design.md`      | How — technical approach and architecture decisions |
| Tasks       | `tasks.md`       | Implementation checklist with checkboxes            |
| Metadata    | `.openspec.yaml` | Change metadata (schema, created date)              |

Artifact dependency graph (from official `spec-driven` schema):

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

Dependencies are enablers, not gates. You can skip `design` if not needed.

### Spec Format (Domain Specs)

Domain specs live at `openspec/specs/<domain>/spec.md` and use Requirements/Scenarios:

```markdown
# <Domain> Specification

## Purpose
High-level description of the domain.

## Requirements

### Requirement: <Name>
The system MUST/SHALL/SHOULD <behavior>.

#### Scenario: <Name>
- GIVEN <precondition>
- WHEN <action>
- THEN <expected result>
```

### Delta Spec Format

Delta specs inside change folders use sections to indicate the type of change:

```markdown
# Delta for <Domain>

## ADDED Requirements

### Requirement: <Name>
The system MUST ...

#### Scenario: <Name>
- GIVEN ...
- WHEN ...
- THEN ...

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

---

## Templates

- `openspec/specs/template.md` — domain spec structure (Requirements/Scenarios).
- `openspec/changes/template.md` — change folder structure and artifact templates.

---

## Validation Gates

- `check_spec_deltas` enforces that code changes include at least one spec artifact
  in `openspec/specs/<domain>/spec.md` or `openspec/changes/<slug>/`.
- Domain specs are validated for `## Purpose`, `### Requirement:`, and `#### Scenario:` sections.
- Change folders are validated for `proposal.md` existence.
- `tasks.md` is part of the required operating contract for active changes, even when the task list
  is short.
- `design.md` is required for architecture-affecting, cross-boundary, control-plane, or
  runtime-contract changes.
- Delta specs are validated for `## ADDED/MODIFIED/REMOVED Requirements` sections.

Operationally, this workflow must also stay aligned with the surrounding repository planes:

1. **OpenSpec** owns proposal / delta / design / tasks / archive truth.
2. **DocOS** owns documentation classification, discoverability, stable paths, and governance.
3. **YouTrack/GitLab control-plane tooling** owns execution state, ownership transitions, and
   delivery coordination.
4. **Docker/CI/runtime tooling** owns executable proof and runtime validation.

That split keeps SSOT boundaries explicit and prevents the spec layer from absorbing work-tracking
or runtime responsibilities.

---

## Storage Rules

- Domain specs: `openspec/specs/<domain>/spec.md` (one per domain).
- Active changes: `openspec/changes/<slug>/` (folder per change).
- Archived changes: `openspec/changes/archive/<date-slug>/` (preserves full context).
- Decisions: `docs/ssot/adr/` (not in `openspec/`).

---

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

---

## References

- `docs/ssot/dec/08_OPENSPEC_ONLY_SDD_TOOLCHAIN.md`
- `docs/ssot/dec/01_OPEN_SPEC_GOVERNANCE.md`
- `openspec/specs/README.md`
- [OpenSpec Getting Started](https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md)
- [OpenSpec Commands](https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md)
- [OpenSpec CLI](https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md)
- [OpenSpec Concepts](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md)
