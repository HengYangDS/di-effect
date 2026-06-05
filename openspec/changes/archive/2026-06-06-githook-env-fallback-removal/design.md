# Design: githook-env-fallback-removal

## Reuse Decision

Reuse the existing canonical helpers:

- `di_effect_tooling.repo.env.files.merge_process_env`
- `di_effect_tooling.repo.env.resolution.resolve_tools_env_file`
- `di_effect_stdlib.io.text.read_lines`

The hook entrypoints already call `repo_loading.ensure_repo_import_paths()` before importing runtime
modules, so the deleted hook-local env module is not a required bootstrap boundary.

## Implementation

- Replace `_hook.repo.env` imports in changed-scope, pre-commit, pre-push, and commit-msg runtime
  modules with direct canonical helper imports.
- Delete `.githooks/_hook/repo/env.py`.
- Remove `repo_env` surface tagging and changed-test routing because the surface no longer exists.
- Remove the deleted module from text-handle allowlists.
- Add residue-boundary patterns for the deleted path, import path, and fallback helper markers.

## Risk

The main behavioral risk is import timing in hook runtime modules. Existing top-level hook
entrypoints mitigate that by resolving the repository runtime interpreter and ensuring repo import
paths before importing family runtime modules.

The regression risk is stale policy fixtures continuing to treat the deleted surface as legitimate.
The layout, private-access, alias-boundary, text-boundary, Python-target, and residue-boundary tests
are updated so the deleted surface is not modeled as live.
