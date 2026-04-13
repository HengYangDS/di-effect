# Tasks: Canonicalize tooling runtime surfaces

______________________________________________________________________

## Status

- State: archived
- Progress: 11/11 completed
- Last Updated: 2026-03-29

______________________________________________________________________

## Completed Work

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm shared repo runtime logic was still being owned by `scripts.*` helper modules.
- [x] 0.2 Route the change to `runtime-boundary-loading`, `runtime-readiness`, and
  `proof-baseline`.

______________________________________________________________________

## Implementation

- [x] 1.1 Move shared Docker autonomy runtime behavior into canonical package-owned repo modules.
- [x] 1.2 Move GitLab validation runtime, external quality tool catalog/advisory planning, and
  quality inventory coverage/rendering into canonical package-owned repo modules.
- [x] 1.3 Thin the affected script entrypoints to Typer orchestration surfaces and delete obsolete
  script-local shared helper modules.
- [x] 1.4 Keep `di_effect_tooling.mcp smoke` bound to the current checkout root for runtime
  evidence and smoke output paths even when installed or user-level configs still point at a
  different checkout.

______________________________________________________________________

## Validation

- [x] 2.1 Add or update unit coverage for the new package-owned runtime and proof helpers.
- [x] 2.2 Run targeted `ruff check`, module layout, and script-private-access validation on the
  touched runtime and proof surfaces.
- [x] 2.3 Regenerate `docs/_generated/quality_tooling_inventory.md` and verify the inventory check.
- [x] 2.4 Run targeted MCP smoke/runtime regression coverage and a changed-only policy pass with
  fresh MCP service invocation evidence written under the active checkout.

______________________________________________________________________

## Closeout

- [x] 3.1 Validate the active OpenSpec change, complete the protected commit, and push to
  `origin/dev`.
