# Change Template

Each change is a folder under `openspec/changes/`.

The canonical authoring templates now live in the default project-local schema at
`openspec/schemas/di-effect-spec-driven/templates/`. Use `openspec instructions <artifact>`
as the source of truth for the current template and instruction text; use this document as a
compact reference only.

---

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

---

## Completeness Requirements

Every active change folder must contain at least:

1. `.openspec.yaml`
1. `proposal.md`
1. `tasks.md`
1. `specs/<capability>/spec.md` for at least one declared capability

Additionally:

- `design.md` is policy-required for new top-level capabilities and for changes that cross
  meaningful package, runtime, control-plane, or ownership boundaries.
- `proposal.md` capability bullets must include structured routing metadata:
  - every capability bullet: `primary invariant=<...>`
  - modified capabilities: `via=<sub-capability>`
  - modified capability `via=` labels must resolve to the live registry in
    `openspec/specs/<capability>/design.md`
- if a work item spans multiple independent primary invariants, split it into separate
  changes or separately classified change units before implementation.
- `tasks.md` must include a synchronized `## Status` block with `State`, `Progress`, and
  `Last Updated` lines.

The `check_openspec_change_completeness` gate enforces these rules.

---

## Change Metadata

Default metadata uses the project-local official schema:

```yaml
schema: di-effect-spec-driven
created: 2026-03-25
```

Use `openspec schema which di-effect-spec-driven` and
`openspec schema validate di-effect-spec-driven` when adjusting the schema.

---

## Create And Fill A Change

```bash
openspec new change <slug>
openspec status --change <slug> --json
openspec instructions proposal --change <slug> --json
openspec instructions specs --change <slug> --json
openspec instructions design --change <slug> --json
openspec instructions tasks --change <slug> --json
```

The default schema is `di-effect-spec-driven`, so those instructions resolve against the
project-local templates under `openspec/schemas/di-effect-spec-driven/`.

---

## Template Sources

- Proposal template: `openspec/schemas/di-effect-spec-driven/templates/proposal.md`
- Design template: `openspec/schemas/di-effect-spec-driven/templates/design.md`
- Delta spec template: `openspec/schemas/di-effect-spec-driven/templates/spec.md`
- Tasks template: `openspec/schemas/di-effect-spec-driven/templates/tasks.md`

---

## Closeout

When all active tasks are complete, prefer:

```bash
python -m scripts.maintenance.archive_openspec_change <slug> --yes
```

That command runs official `openspec archive` first and then applies the existing archive
cleanup routines so archived `tasks.md` state and archive layout remain canonical.
