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
├── proposal.md           # Why, what changes, impact (required)
├── tasks.md              # Implementation checklist (required)
├── design.md             # Technical decisions (required for cross-boundary changes)
└── specs/<domain>/spec.md  # Delta specs (required for valid active changes)
```

See `template.md` for detailed artifact templates and completeness requirements.

The `check_openspec_change_completeness` gate enforces that every active change
folder contains at least `.openspec.yaml`, `proposal.md`, `tasks.md`, and one
delta spec under `specs/<domain>/spec.md`.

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
openspec new change <slug>      # Create change folder and .openspec.yaml
openspec list                   # List active changes
openspec show <slug>            # Show change details and artifact status
openspec validate <slug>        # Validate artifact completeness
openspec archive <slug>         # Archive completed change
```

Current CLI behavior matters here: `openspec new change <slug>` seeds the change
directory plus `.openspec.yaml`, but it does **not** auto-create `proposal.md`,
`tasks.md`, `design.md`, or delta specs. In this repository those artifacts are
added through the `/opsx:*` workflow or created manually from templates, and the
local completeness gate blocks implementation-ready changes until they exist.

- **Active changes** live directly under `openspec/changes/`.
- **Archived changes** move to `openspec/changes/archive/<date-slug>/` on completion.
- **Accepted domain specs** stay under `openspec/specs/<domain>/spec.md`; do **not** add
  status-based layers such as `active/` or `archive/` beneath `openspec/specs/`.
- Do **not** create a nested `active/` directory inside `openspec/changes/`; the parent
  directory is already the active surface.
- Update `tasks.md` checkboxes as implementation progresses; `openspec list` reads checkbox state,
  not the human-readable status block.
- Keep a small completed `Change Preparation` section when proposal/spec/design scaffolding is
  already in place so CLI progress matches the real change state.
- Keep a human-readable status block in the change-local `tasks.md` so the current state is visible
  without external trackers.
- A change remains active until `openspec archive <slug>` runs; do **not** invent extra status
  folders to represent “non-active” work.
- Archive integrity is enforced separately by
  `python -m scripts.maintenance.normalize_openspec_archive_layout --check`; use the existing
  normalizer instead of hand-editing archive folder names or status blocks.

## Writing Quality

- **信** (faithful): every conclusion backed by validation evidence.
- **达** (clear): lead with concise summary, then details.
- **雅** (elegant): consistent terminology, short active sentences.
