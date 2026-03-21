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
├── proposal.md           # Intent, scope, approach
├── design.md             # Technical decisions (optional)
├── tasks.md              # Implementation checklist (optional)
└── specs/<domain>/spec.md  # Delta specs (optional)
```

See `template.md` for detailed artifact templates.

## Workflow

```
/opsx:propose <slug>  →  /opsx:apply  →  /opsx:archive
```

- **Active changes** live directly under `openspec/changes/`.
- **Archived changes** move to `openspec/changes/archive/<date-slug>/` on completion.

## Writing Quality

- **信** (faithful): every conclusion backed by validation evidence.
- **达** (clear): lead with concise summary, then details.
- **雅** (elegant): consistent terminology, short active sentences.
