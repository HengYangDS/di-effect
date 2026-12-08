# Tasks

## 1. The lock

- [x] 1.1 Resolve `uv.lock` with `uv lock --upgrade` and verify the diff touches only resolved
      versions and hashes: no `dependencies` list and no `[tool.uv]` setting changes.
- [x] 1.2 List every moved package with its old and new version, and verify each new version's
      publication time is more than 24 hours before the resolution.
- [x] 1.3 Search the tree for `sys.version_info`, `pydantic.v1`, `typing_extensions` and legacy or
      compatibility shims, and verify the search returns nothing that exists for an older library
      release. Record the result in the design rather than deleting on a guess.

## 2. Tools and pipeline

- [x] 2.1 Set `uv` to 0.13.13 and the Mise floor to 2026.12.4 in `.config/mise/config.toml`, set the
      same release as `mise_version` in `.config/ci/verification.toml`, and verify `mise ls` reports
      each pin at the new version.
- [x] 2.2 Regenerate `.config/mise/mise.lock` and verify `mise install --locked` accepts it without
      changing a version.
- [x] 2.3 Verify each `uses:` line in the generated workflow against the commit its action's latest
      eligible release tag names, and record with its owner the one that diverges instead of editing
      the generated file.

## 3. Verification

- [x] 3.1 Run `mise run bootstrap` and `mise run check` in the lane and verify every session passes
      on the upgraded lock.
- [x] 3.2 Run `openspec validate supply-chain-refresh --strict` and verify it passes.

## Workflow follow-up

- Run the repository's full proof through ETHOS on the exact commit, then land by ETHOS's own
  commands and archive the change.
