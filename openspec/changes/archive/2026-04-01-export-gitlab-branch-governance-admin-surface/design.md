# Design: Export GitLab branch-governance admin surface

______________________________________________________________________

## Scope

Add one local-first export command that derives operator-facing GitLab admin material from the
tracked governance policy without calling GitLab APIs.

______________________________________________________________________

## Decisions

### Single contract, multiple projections

The tracked TOML policy remains the only authority. The package helper will expose:

- one JSON-serializable payload builder
- one contributor-baseline Markdown renderer
- one operator-checklist Markdown renderer

This keeps docs, checks, and exports aligned without introducing a second hand-maintained mapping.

### Export command stays local and explicit

The new generator will:

- read only local tracked policy state
- emit `markdown` or `json`
- write to stdout by default
- optionally write one explicit output file
- support `--check` when an output file is supplied

This keeps the workflow local-first and edition-agnostic while still making admin/audit handoff
easy.

### No GitLab API coupling

This change deliberately avoids live GitLab API mutation or validation. The goal is to harden the
local contract surface first, not to couple normal development to hosted access.
