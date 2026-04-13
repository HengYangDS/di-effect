# Changes

Changes are proposed modifications to the system, packaged as folders following the
OpenSpec change model.

______________________________________________________________________

## When To Create A Change

- Any behavior, contract, or workflow modification that is more than a one-line correction.
- Cross-module refactors that change ownership, dependency direction, or proof surfaces.
- Any work that benefits from explicit proposal, design, or capability delta artifacts.

______________________________________________________________________

## Structure

Each change is a folder, not a flat file:

```text
openspec/changes/<slug>/
├── .openspec.yaml              # Change metadata — schema and created date (required)
├── proposal.md                 # Why, what changes, and impacted capabilities (required)
├── tasks.md                    # Implementation checklist (required)
├── design.md                   # Technical decisions (required for cross-boundary or new-capability work)
└── specs/<capability>/spec.md  # Delta specs for changed or new capabilities
```

See [`template.md`](template.md) for detailed artifact templates and completeness requirements.

The [`check_openspec_change_completeness`](../../scripts/checks/check_openspec_change_completeness.py)
gate enforces that every active change folder
contains at least `.openspec.yaml`, `proposal.md`, `tasks.md`, and one delta spec under
[`openspec/specs/`](../specs/README.md) (`specs/<capability>/spec.md`).

______________________________________________________________________

## Workflow

### Quick Path

```text
/opsx:propose <slug>  →  /opsx:apply  →  python -m scripts.maintenance.archive_openspec_change <slug> --yes
```

### CLI Equivalents

```bash
openspec new change <slug>
openspec list
openspec status --change <slug> --json
openspec instructions proposal --change <slug> --json
openspec validate --changes
openspec archive <slug> --yes
python -m scripts.maintenance.archive_openspec_change <slug> --yes
python -m scripts.maintenance.archive_openspec_change <slug> --yes --skip-specs
```

The repo-local `archive_openspec_change` helper is a closeout wrapper, not a new lifecycle
authority: it runs official `openspec archive` first and then applies the existing archive
cleanup routines. Use `--skip-specs` only when live specs are already synchronized or the
change does not need live spec materialization.

______________________________________________________________________

## Official Vs Repo-Local Layers

Use official OpenSpec surfaces first:

- `openspec new change <slug>`
- `openspec status --change <slug> --json`
- `openspec instructions <artifact> --change <slug> --json`
- `openspec validate --changes` or `openspec validate --specs`
- `openspec archive <slug>`
- `openspec update`

Repository-local layers are additive only:

- [`openspec/config.yaml`](../config.yaml) adds project context and generation rules.
- [`openspec/schemas/di-effect-spec-driven/schema.yaml`](../schemas/di-effect-spec-driven/schema.yaml) customizes templates and instructions without
  replacing OpenSpec lifecycle semantics.
- [`check_openspec_change_completeness`](../../scripts/checks/check_openspec_change_completeness.py)
  adds repository policy on direct capability routing,
  optional dynamic facet validation, `subject=` / `reuse=` proposal metadata,
  `design.md` requirements for new capabilities, and synchronized `tasks.md` status lines.
- [`check_openspec_taxonomy_overview`](../../scripts/checks/check_openspec_taxonomy_overview.py)
  verifies that the published taxonomy overview in
  [`openspec/specs/README.md`](../specs/README.md) matches the live capability specs instead of drifting as a
  second hand-maintained map.
- [`.config/tooling/repo/openspec_history_normalization.toml`](../../.config/tooling/repo/openspec_history_normalization.toml) interprets archived legacy
  capability, `via=`, and facet metadata for derived routing evidence only; it does not
  loosen active proposal routing rules.
- [`check_openspec_artifact_paths`](../../scripts/checks/check_openspec_artifact_paths.py)
  rejects legacy path residue or invented status trees.
- [`normalize_openspec_archive_layout`](../../scripts/maintenance/normalize_openspec_archive_layout.py)
  cleans up legacy archive residue; it does not replace
  `openspec archive <slug>` as the lifecycle authority.
- [`archive_openspec_change`](../../scripts/maintenance/archive_openspec_change.py)
  composes official `openspec archive` with the existing archive
  cleanup routines so repo-local archive closeout stays canonical.
- [`cleanup_openspec_workspace_residue`](../../scripts/maintenance/cleanup_openspec_workspace_residue.py)
  checks and optionally removes fileless active-change shell directories in the current checkout
  when workspace residue makes official `openspec list` look active while Git still reports a
  clean tree; it does not redefine official lifecycle semantics.

Do not create a second workflow dialect around these local checks. They extend the official
artifact graph; they do not replace it.

______________________________________________________________________

## Shared Skill Integration

The tracked shared OpenSpec action layer lives under:

- [`skills/openspec-propose/SKILL.md`](../../skills/openspec-propose/SKILL.md)
- [`skills/openspec-apply-change/SKILL.md`](../../skills/openspec-apply-change/SKILL.md)
- [`skills/openspec-archive-change/SKILL.md`](../../skills/openspec-archive-change/SKILL.md)
- [`skills/openspec-explore/SKILL.md`](../../skills/openspec-explore/SKILL.md)

These skills are agent-agnostic. The repository-specific extension layer lives under
[`skills/di-effect-openspec-workflow/SKILL.md`](../../skills/di-effect-openspec-workflow/SKILL.md).

Canonical activation starts at the repo root [`AGENTS.md`](../../AGENTS.md), which points hosts to the
tracked workflow surfaces under [`rules/agents/agents.md`](../../rules/agents/agents.md), [`skills/README.md`](../../skills/README.md), [`openspec/specs/README.md`](../specs/README.md), and the
tracked [`docs/_meta/agent_manifest.json`](../../docs/_meta/agent_manifest.json). Vendor-specific
wrapper roots are optional consumers only.

______________________________________________________________________

## Change Rules

- Active changes live directly under [`openspec/changes/`](./).
- Archived changes move to [`openspec/changes/archive/`](archive/) `<date-slug>/` on completion.
- Accepted capability specs stay under [`openspec/specs/`](../specs/README.md)
  `<capability>/spec.md`; do not add status-based layers such as `active/` or `archive/`
  beneath [`openspec/specs/`](../specs/README.md).
- Route active proposals directly to live capability names. Do not require legacy `via=`
  metadata for active changes.
- Every capability bullet MUST declare `subject=` and `reuse=` metadata. Allowed
  reuse decisions are `reuse`, `extend`, `extract`, and `new`.
- Optional `facet:<axis>=<value[,value]>` metadata may add dynamic routing context on a
  capability bullet, but facets never change ownership.
- Archived history may be interpreted through the tracked history-normalization policy for
  evidence generation, but active changes must not rely on historical aliases or legacy
  facet axes.
- Update `tasks.md` checkboxes as implementation progresses; `openspec list` reads checkbox
  state, not the human-readable status block.
- Keep a small completed `Change Preparation` section when proposal, spec, and design scaffolding
  are already in place so CLI progress matches the real change state.
- Keep a human-readable status block in the change-local `tasks.md` so the current state is visible
  without external trackers.
- A change remains active until official `openspec archive <slug>` runs; do not invent extra
  status folders to represent non-active work.

______________________________________________________________________

## Writing Quality

- 信: every conclusion backed by validation evidence.
- 达: lead with concise summary, then details.
- 雅: consistent terminology, short active sentences.
