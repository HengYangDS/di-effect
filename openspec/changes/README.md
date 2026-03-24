# Changes

Changes are proposed modifications to the system, packaged as **folders** following
the [OpenSpec change model](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md#changes).

## When To Create A Change

- Any non-trivial behavior or interface modification.
- Cross-module refactors that change ownership or dependencies.
- Any change that benefits from explicit proposal, design, or spec deltas.

## Structure

Each change is a folder, **not a flat file**:

```
openspec/changes/<slug>/
├── .openspec.yaml        # Change metadata — schema and created date (required)
├── proposal.md           # Intent, scope, approach (required)
├── tasks.md              # Implementation checklist (required)
├── design.md             # Technical decisions (required for cross-boundary changes)
└── specs/<domain>/spec.md  # Delta specs (recommended)
```

See `template.md` for detailed artifact templates and completeness requirements.

The `check_openspec_change_completeness` gate enforces that every active change
folder contains at least `.openspec.yaml`, `proposal.md`, and `tasks.md`.

## Configuration

The project-level `openspec/config.yaml` sets:
- **Default schema** (`spec-driven`) — applied to new changes automatically.
- **Context** — project conventions injected into all AI artifact generation.
- **Rules** — per-artifact generation rules (proposal, specs, design, tasks).

Each change folder's `.openspec.yaml` can override the default schema.

## Schema Resolution Order

When OpenSpec resolves which schema to use for a change:

1. CLI flag: `--schema <name>`
2. Change metadata: `.openspec.yaml` in the change folder
3. Project config: `openspec/config.yaml`
4. Built-in default: `spec-driven`

## Workflow

### Quick Path (core profile)

```
/opsx:propose <slug>  →  /opsx:apply  →  /opsx:archive
```

### Expanded Path

```
/opsx:explore  →  /opsx:new  →  /opsx:continue  →  /opsx:ff  →  /opsx:apply  →  /opsx:verify  →  /opsx:archive
```

### CLI Equivalents

```bash
openspec new change <slug>      # Create change folder
openspec list                   # List active changes
openspec show <slug>            # Show change details and artifact status
openspec validate <slug>        # Validate artifact completeness
openspec archive <slug>         # Archive completed change
```

- **Active changes** live directly under `openspec/changes/`.
- **Archived changes** move to `openspec/changes/archive/<date-slug>/` on completion.
- Do **not** create a nested `active/` directory inside `openspec/changes/`; the parent
  directory is already the active surface.
- Update `tasks.md` checkboxes as implementation progresses; status lives in the change folder.
- A change remains active until `openspec archive <slug>` runs; do **not** invent extra status
  folders to represent “non-active” work.

## Writing Quality

- **信** (faithful): every conclusion backed by validation evidence.
- **达** (clear): lead with concise summary, then details.
- **雅** (elegant): consistent terminology, short active sentences.
