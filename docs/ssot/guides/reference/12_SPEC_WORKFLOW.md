# Spec Workflow (OpenSpec)

- **Status**: Active
- **Last Updated**: 2026-03-21
- **Decision**: `openspec/decisions/active/0008-openspec-only-sdd-toolchain.md`
- **Reference map**: [Reference Guides Index](README.md)
- **Back**: [Guides - Reference](README.md)

---

## Tool Selection

**OpenSpec** is the sole Spec-Driven Development (SDD) tool in this project.

- Official site: https://openspec.dev/
- Official repo: https://github.com/Fission-AI/OpenSpec
- Official docs: https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md

A previously listed competing SDD workflow (DEC-0005) was **never used** and has been **removed** (DEC-0008).

---

## Scope

- Applies to repo-local OpenSpec surface under `openspec/`.
- Complements SSOT/ADR as the authoritative source for architecture decisions.
- CLI-first is the default path (`openspec` CLI). Slash commands (`/opsx:*`) are the
  AI-assistant-driven bridge.

Boundary notes:

1. OpenSpec official default layout is `openspec/specs/` and `openspec/changes/`.
1. This repo extends the OpenSpec surface with `openspec/decisions/` for local decision records.
1. `openspec/` is the only accepted spec-delta root.

Execution notes:

1. OpenSpec must be invoked through CLI-first workflow.
1. MCP/IDE integrations are bridge adapters only, not semantic owners.
1. Repo-local checks (`check_spec_deltas`) supplement but do not replace official tooling.

---

## SDD Full Lifecycle

OpenSpec provides the complete Spec-Driven Development lifecycle:

```
explore ──► propose ──► apply ──► verify ──► archive
                │
                ▼
        ┌── proposal.md
        ├── specs/ (delta specs)
        ├── design.md
        └── tasks.md
```

### Default Quick Path (core profile)

```
/opsx:propose ──► /opsx:apply ──► /opsx:archive
```

### Expanded Path (custom workflow selection)

```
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

| Artifact       | File              | Purpose                                             |
| -------------- | ----------------- | --------------------------------------------------- |
| Proposal       | `proposal.md`     | Why and what — captures intent, scope, and approach |
| Delta Specs    | `specs/**/*.md`   | What's changing — ADDED/MODIFIED/REMOVED sections   |
| Design         | `design.md`       | How — technical approach and architecture decisions  |
| Tasks          | `tasks.md`        | Implementation checklist with checkboxes             |
| Metadata       | `.openspec.yaml`  | Change metadata (schema, created date)               |

Artifact dependency graph (from official `spec-driven` schema):

```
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

### Delta Spec Format

Delta specs use sections to indicate the type of change:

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

## Repo-Local Extensions

This project extends the standard OpenSpec layout with:

1. **`openspec/decisions/`**: Local decision records (lightweight ADRs) that complement
   `docs/ssot/adr/`. Use for tooling/process decisions that don't warrant a full SSOT ADR.

2. **Front-matter metadata**: All specs, changes, and decisions include YAML front-matter with
   `id`, `status`, `owner`, `date`, `summary`, `links`, and `ssot_refs` for traceability.

3. **Repo-local validation gate**: `scripts/checks/check_spec_deltas.py` enforces that code
   changes include at least one spec delta in `openspec/specs/active/`, `openspec/changes/active/`,
   or `openspec/decisions/active/`.

---

## Templates

- `openspec/specs/template.md` — spec content.
- `openspec/changes/template.md` — implementation deltas and validation notes.
- `openspec/decisions/template.md` — durable choices.

---

## Validation Gates

- Spec delta check enforces at least one spec artifact accompanies code changes.
- Promote architecture boundary changes to SSOT ADRs.

---

## Storage Rules

- All spec artifacts remain repo-local under `openspec/specs/`, `openspec/changes/`,
  and `openspec/decisions/`.
- Root folders are control surfaces; active artifacts belong under `active/`.
- Archived artifacts move to `archive/` with date prefix.
- External tooling output is acceptable only if committed into those folders.

---

## MCP Bridge

The `di-effect-spec-native` MCP server provides bridge access for AI assistants:

| MCP Tool              | Purpose                                        |
| --------------------- | ---------------------------------------------- |
| `openspec_cli`        | Execute OpenSpec CLI with local-first fallbacks |
| `spec_bridge_status`  | Check toolchain readiness                       |
| `spec_toolchain_probe`| Run full readiness probe                        |

Minimal verification:

```powershell
# OpenSpec CLI reachable
openspec --help

# Repo-local spec delta check reachable
python -m scripts.checks.check_spec_deltas
```

---

## References

- `openspec/decisions/active/0008-openspec-only-sdd-toolchain.md`
- `openspec/decisions/active/0001-open-spec-governance.md`
- `openspec/specs/README.md`
- https://github.com/Fission-AI/OpenSpec/blob/main/docs/getting-started.md
- https://github.com/Fission-AI/OpenSpec/blob/main/docs/commands.md
- https://github.com/Fission-AI/OpenSpec/blob/main/docs/cli.md
- https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md
