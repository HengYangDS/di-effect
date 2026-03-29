# Proposal: Harden tools env SSOT and CLI sync boundaries

---

## Why

Reduce collaboration drift by centralizing tracked tool defaults in SSOT-backed env sources, aligning
CLI surfaces with the repo-standard framework, and narrowing CLI inventory sync to its generated
boundary.

---

## What Changes

In scope:

- Route tracked tool defaults through canonical env/default resolution instead of duplicating inline
  literals in scripts and tool entrypoints.

- Expand repo policy checks so duplicated tracked env defaults are detected across `scripts/` and
  `tools/`.

- Align `check_doc_depth` and `check_doc_orphan` with the repo-standard Typer CLI surface and keep
  tracked shell completions in sync.

- Make `sync_cli_inventory` refresh only the generated inventory block, without rewriting unrelated
  runbook content.

Out of scope:

- Reworking the broader SSOT document split/merge migration already in progress.
- Introducing tracked local secrets, usernames, or machine-specific paths.
- Renaming existing public CLI commands.

---

## Impact

- Affected specs:

  - [OpenSpec governance-oriented spec group](../../../specs/README.md#governance-oriented)

- Affected code/tests:

  - [scripts/](../../../../scripts)
  - [tools/](../../../../tools)

- Validation:

  - Keep the targeted checks for this change green before archive.

---

## Design Notes

Use canonical env/default mappings as the single tracked source of truth for tool defaults, keep
local-only values in `.local` overlays, and treat generated CLI artifacts as boundary-scoped
outputs. For runbook inventory sync, format the generated table block in isolation and preserve the
rest of the document exactly as authored.
