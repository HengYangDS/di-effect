# Change Template

Each change is a folder under [`openspec/changes/`](./).

The canonical authoring templates live in the default project-local schema at
[`openspec/schemas/di-effect-spec-driven/templates/`][schema-openspec-templates]. Use
`di-effect repo openspec official instructions <artifact>` as the source of truth for the current
template and instruction text; use this document as a compact reference only.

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

- `design.md` is policy-required for new capabilities and for changes that cross meaningful package,
  runtime, control-plane, or ownership boundaries. It is also required when a proposal declares
  `reuse=extract`.
- `proposal.md` capability bullets must use direct capability routing metadata:

  - new capabilities: `subject=<...>`, `reuse=<new|extract>`, `primary invariant=<...>`, and
    `reason=<...>`
  - modified capabilities: `subject=<...>`, `reuse=<reuse|extend|extract>`, and `change=<...>`
  - active dynamic coverage: `facet:lifecycle=<...>`, `facet:surface=<...>`, and at least one
    authority coverage axis such as `facet:authority=<...>`, `facet:support_status=<...>`, or
    `facet:backend_boundary=<...>`, satisfying the tracked coverage policy in
    [`.config/tooling/repo/openspec_dynamic_facets.toml`][policy-openspec-dynamic-facets]

- active proposals must route directly by live capability name rather than retired `via=` labels.
- choose one stable `subject=` boundary before writing capability bullets; one active subject must
  resolve to one owner surface and one active change at a time.
- if a work item spans multiple independent live capability invariants, split it into separate
  changes or separately classified change units before implementation.
- `tasks.md` must include a synchronized `## Status` block with `State`, `Progress`, and
  `Last Updated` lines.

The `di-effect repo openspec check change-completeness` gate enforces these rules.

---

## Reference Hygiene

- Prefer canonical public command-plane references such as `di-effect ...` when documenting
  repository entrypoints and proof lanes.
- When a concrete repo path is required, cite the current semantic path only; do not reference
  noncanonical flat forms such as
  `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/checks/check_*.py`,
  `tests/unit/di_effect_tooling/repo/commands/test_check_*.py`, or retired pre-split
  `packages/di-effect-tooling/src/di_effect_tooling/repo/commands/run/tests/...` helper shells.

---

## Create And Fill A Change

```bash
di-effect repo openspec official new change <slug>
di-effect repo openspec official status --change <slug> --json
di-effect repo openspec official instructions proposal --change <slug> --json
di-effect repo openspec official instructions specs --change <slug> --json
di-effect repo openspec official instructions design --change <slug> --json
di-effect repo openspec official instructions tasks --change <slug> --json
```

---

## Closeout

When all active tasks are complete, prefer:

```bash
di-effect repo openspec official archive <slug> --yes
```

After the official archive succeeds, run `di-effect repo openspec archive-layout --check` and
`di-effect repo openspec check live-spec-diff` so repo-local archive shape and the live-spec scope
and scenario guard remain canonical.

If live specs are already synchronized or the change is doc or tooling-only, use:

```bash
di-effect repo openspec official archive <slug> --yes --skip-specs
```

[policy-openspec-dynamic-facets]: ../../.config/tooling/repo/openspec_dynamic_facets.toml
[schema-openspec-templates]: ../schemas/di-effect-spec-driven/templates/
