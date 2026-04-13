# Change Template

Each change is a folder under [`openspec/changes/`](./).

The canonical authoring templates live in the default project-local schema at
[`openspec/schemas/di-effect-spec-driven/templates/`](../schemas/di-effect-spec-driven/templates/).
Use `openspec instructions <artifact>`
as the source of truth for the current template and instruction text; use this document as a
compact reference only.

______________________________________________________________________

## Folder Structure

```text
openspec/changes/<slug>/
├── .openspec.yaml              # Change metadata (required)
├── proposal.md                 # Why and what (required)
├── tasks.md                    # Implementation checklist (required)
├── design.md                   # How and boundary decisions (required by policy for some changes)
└── specs/
    └── <capability>/
        └── spec.md             # Delta requirements for one capability
```

______________________________________________________________________

## Completeness Requirements

Every active change folder must contain at least:

1. `.openspec.yaml`
1. `proposal.md`
1. `tasks.md`
1. `specs/<capability>/spec.md` for at least one declared capability

Additionally:

- `design.md` is policy-required for new capabilities and for changes that cross meaningful
  package, runtime, control-plane, or ownership boundaries. It is also required when a proposal
  declares `reuse=extract`.

- `proposal.md` capability bullets must use direct capability routing metadata:

  - new capabilities: `subject=<...>`, `reuse=<new|extract>`, `primary invariant=<...>`, and `reason=<...>`
  - modified capabilities: `subject=<...>`, `reuse=<reuse|extend|extract>`, and `change=<...>`
  - optional dynamic context: `facet:<axis>=<value[,value]>`

- active proposals must route directly by live capability name rather than legacy `via=` labels.

- choose one stable `subject=` boundary before writing capability bullets; one active subject must
  resolve to one owner surface and one active change at a time.

- if a work item spans multiple independent live capability invariants, split it into separate
  changes or separately classified change units before implementation.

- `tasks.md` must include a synchronized `## Status` block with `State`, `Progress`, and
  `Last Updated` lines.

The `check_openspec_change_completeness` gate enforces these rules.

______________________________________________________________________

## Create And Fill A Change

```bash
openspec new change <slug>
openspec status --change <slug> --json
openspec instructions proposal --change <slug> --json
openspec instructions specs --change <slug> --json
openspec instructions design --change <slug> --json
openspec instructions tasks --change <slug> --json
```

______________________________________________________________________

## Closeout

When all active tasks are complete, prefer:

```bash
python -m scripts.maintenance.archive_openspec_change <slug> --yes
```

That command runs official `openspec archive` first and then applies the existing archive
cleanup routines so archived `tasks.md` state and archive layout remain canonical.

If live specs are already synchronized or the change is doc or tooling-only, use:

```bash
python -m scripts.maintenance.archive_openspec_change <slug> --yes --skip-specs
```
