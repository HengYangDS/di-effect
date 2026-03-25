# Changes

Changes are proposed modifications to the system, packaged as **folders** following
the [OpenSpec change model](https://github.com/Fission-AI/OpenSpec/blob/main/docs/concepts.md#changes).

---

## When To Create A Change

- Any behavior, contract, or workflow modification that is more than a one-line correction.
- Cross-module refactors that change ownership, dependency direction, or proof surfaces.
- Any work that benefits from explicit proposal, design, or capability delta artifacts.

---

## Structure

Each change is a folder, **not a flat file**:

```text
openspec/changes/<slug>/
├── .openspec.yaml              # Change metadata — schema and created date (required)
├── proposal.md                 # Why, what changes, and impacted capabilities (required)
├── tasks.md                    # Implementation checklist (required)
├── design.md                   # Technical decisions (required for cross-boundary or new-capability work)
└── specs/<capability>/spec.md  # Delta specs for changed or new capabilities
```

See `template.md` for detailed artifact templates and completeness requirements.

The `check_openspec_change_completeness` gate enforces that every active change
folder contains at least `.openspec.yaml`, `proposal.md`, `tasks.md`, and one
delta spec under `specs/<capability>/spec.md`.

---

## Configuration

The project-level `openspec/config.yaml` sets:

- **Default schema** (`di-effect-spec-driven`) — a project-local official schema under
  `openspec/schemas/di-effect-spec-driven/`.
- **Context** — project conventions injected into all AI artifact generation.
- **Rules** — per-artifact generation rules layered on top of the default schema.

Each change folder's `.openspec.yaml` can override the default schema. Use
`openspec schema which di-effect-spec-driven` to confirm resolution and
`openspec schema validate di-effect-spec-driven` to validate the project-local schema.

---

## Schema Resolution Order

When OpenSpec resolves which schema to use for a change:

1. CLI flag: `--schema <name>`
1. Change metadata: `.openspec.yaml` in the change folder
1. Project config: `openspec/config.yaml`
1. Built-in default: `spec-driven`

---

## Workflow

### Quick Path

```text
/opsx:propose <slug>  →  /opsx:apply  →  python -m scripts.maintenance.archive_openspec_change <slug> --yes
```

Use `/opsx:archive` only after verifying that the generated local bridge delegates to
`openspec archive`. In this workspace with `openspec 1.2.0`, the generated local
archive skill still describes manual folder moves, so CLI archive remains the
lifecycle authority.

### Expanded Path

```text
/opsx:explore  →  /opsx:new  →  /opsx:continue  →  /opsx:ff  →  /opsx:apply  →  /opsx:verify  →  /opsx:archive
```

### CLI Equivalents

```bash
openspec new change <slug>                  # Create change folder and .openspec.yaml
openspec list                               # List active changes
openspec show <slug>                        # Show change details and artifact status
openspec schema which di-effect-spec-driven # Resolve the project-local default schema
openspec schema validate di-effect-spec-driven
openspec validate --changes                 # Validate active changes
openspec archive <slug> --yes               # Official archive merge + move
python -m scripts.maintenance.archive_openspec_change <slug> --yes
```

Current CLI behavior matters here: `openspec new change <slug>` seeds the change
directory plus `.openspec.yaml`, but it does **not** auto-create `proposal.md`,
`tasks.md`, `design.md`, or delta specs. In this repository those artifacts are
added through the official `openspec status` / `openspec instructions` flow,
through the project-local `di-effect-spec-driven` schema templates, through the
tracked shared OpenSpec skills, or created manually from templates.

The repo-local `archive_openspec_change` helper is a closeout wrapper, not a new
lifecycle authority: it runs official `openspec archive` first and then applies the
existing archive cleanup routines.

---

## Official Vs Repo-Local Layers

Use official OpenSpec surfaces first:

- `openspec new change <slug>`
- `openspec status --change <slug> --json`
- `openspec instructions <artifact> --change <slug> --json`
- `openspec validate --changes` or `openspec validate --specs`
- `openspec archive <slug>`
- `openspec update`

Repository-local layers are additive only:

- `openspec/config.yaml` adds project context and generation rules.
- `openspec/schemas/di-effect-spec-driven/` is a project-local official schema fork;
  it customizes templates and instructions without replacing OpenSpec lifecycle semantics.
- `check_openspec_change_completeness` adds repository policy on proposal capability
  declarations, structured routing metadata, `design.md` requirements for new capabilities,
  and synchronized `tasks.md` status lines.
- `check_openspec_taxonomy_overview` verifies that the published taxonomy overview in
  `openspec/specs/README.md` is derived from the live boundary docs instead of drifting as a
  second hand-maintained map.
- `check_openspec_artifact_paths` rejects legacy path residue or invented status trees.
- `normalize_openspec_archive_layout` cleans up legacy archive residue; it does **not**
  replace `openspec archive <slug>` as the lifecycle authority.
- `archive_openspec_change` composes official `openspec archive` with the existing archive
  cleanup routines so repo-local archive closeout stays canonical.

Do not create a second workflow dialect around these local checks. They extend the official
artifact graph; they do not replace it.

---

## Shared Skill Integration

The tracked shared OpenSpec action layer lives under:

- `skills/openspec-propose/`
- `skills/openspec-apply-change/`
- `skills/openspec-archive-change/`
- `skills/openspec-explore/`

These skills are agent-agnostic. They are meant to be consumed by Codex, Claude, or
any other host that can read tracked `SKILL.md` bundles.

The repository-specific extension layer lives under
`skills/di-effect-openspec-workflow/`. Use it to apply di-effect taxonomy, validation,
and archive-closeout policy on top of the shared OpenSpec workflow contract.

For closeout, prefer the official CLI archive path or
`python -m scripts.maintenance.archive_openspec_change <slug> --yes`; do not replace
archive semantics with manual vendor-specific bridge behavior.

---

## Change Rules

- **Active changes** live directly under `openspec/changes/`.
- **Archived changes** move to `openspec/changes/archive/<date-slug>/` on completion.
- **Accepted capability specs** stay under `openspec/specs/<capability>/spec.md`; do **not** add
  status-based layers such as `active/` or `archive/` beneath `openspec/specs/`.
- Optional capability boundary maps may live beside current truth at
  `openspec/specs/<capability>/design.md`; these clarify ownership and split or merge triggers,
  but `spec.md` remains the only normative requirements surface.
- Do **not** create a nested `active/` directory inside `openspec/changes/`; the parent
  directory is already the active surface.
- Update `tasks.md` checkboxes as implementation progresses; `openspec list` reads checkbox state,
  not the human-readable status block.
- In each `proposal.md` capability bullet, record routing metadata explicitly:
  `primary invariant=<...>` for every capability and `via=<sub-capability>` for modified
  capabilities.
- Keep a small completed `Change Preparation` section when proposal, spec, and design scaffolding
  are already in place so CLI progress matches the real change state.
- Keep a human-readable status block in the change-local `tasks.md` so the current state is visible
  without external trackers.
- A change remains active until official `openspec archive <slug>` runs; do **not** invent extra
  status folders to represent non-active work.
- For repo-local canonical closeout, prefer
  `python -m scripts.maintenance.archive_openspec_change <slug> --yes`; it wraps official
  archive semantics and then applies the existing archive cleanup routines.
- Archive integrity is enforced separately by
  `python -m scripts.maintenance.normalize_openspec_archive_layout --check`; use the existing
  normalizer instead of hand-editing archive folder names or status blocks.

---

## Writing Quality

- **信** (faithful): every conclusion backed by validation evidence.
- **达** (clear): lead with concise summary, then details.
- **雅** (elegant): consistent terminology, short active sentences.
