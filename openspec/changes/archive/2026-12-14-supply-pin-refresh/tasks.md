# Tasks

## 1. The lock

- [x] 1.1 Resolve `uv.lock` with `uv lock --upgrade` under the declared `exclude-newer` and verify
      the diff moves only resolved versions, hashes and the lock's own metadata: no `dependencies`
      list, no `[tool.uv]` setting and no declared floor changes.
- [x] 1.2 List every moved package with its old and new version and verify each new version's
      publication time is at least 24 hours before the resolution, which is the span the lock
      records.

## 2. Tools and pipeline

- [x] 2.1 Set `uv` to 0.13.15, Python to 3.14.11 and the Mise floor to 2026.12.7 in
      `.config/mise/config.toml`, set the same release as `mise_version` in
      `.config/ci/verification.toml`, and verify `mise ls` reports each pin at the new version.
- [x] 2.2 Regenerate `.config/mise/mise.lock` and verify `mise install --locked` accepts it without
      changing a version.
- [x] 2.3 Apply the patch `ethos lane project` previews and verify `--check` then reports no drift,
      so both generated Forge files carry the new Mise release.
- [x] 2.4 Verify each `uses:` commit in the generated workflow against its action's latest eligible
      release tag, and record with the template's owner the one that diverges instead of editing
      the generated file.

## 3. Verification

- [x] 3.1 Run `mise run bootstrap` and `mise run check` in the lane and verify every session passes
      on the upgraded toolchain and lock.
- [x] 3.2 Run `openspec validate supply-pin-refresh --strict` and verify it passes.

## Workflow follow-up

- Run the repository's full proof through ETHOS on the exact commit, then land by ETHOS's own
  commands and archive the change.
