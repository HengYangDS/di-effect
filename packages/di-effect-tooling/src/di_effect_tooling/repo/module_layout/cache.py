"""Module-layout cache fingerprint helpers.

Responsibility: Define module-layout cache identity and compute module-layout fingerprints.
Usage: Import from module-layout entrypoints that need cache identity or fingerprints.
Boundary: Fingerprint inputs only; generic cache lifecycle stays in the check-result owner.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path

from di_effect_core.runtime.fingerprints.content import fingerprint_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import append_path_content_tokens
from di_effect_core.runtime.fingerprints.filesystem_content import path_content_token
from di_effect_tooling.repo.runtime.changed_scope.repo_state import RepoStateScope
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_ENV = 'DI_EFFECT_MODULE_LAYOUT_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_MODULE_LAYOUT_CACHE_PATH'
CACHE_VERSION = 2
DEFAULT_CACHE_PATH = Path('var/cache/module_layout.json')
CACHE_KEY = 'module_layout'

# ============================================================================
# Public API
# ============================================================================


def compute_fingerprint(
    root: Path,
    target_files: list[Path],
    schema: dict,
    *,
    command_path: Path,
    schema_path: Path,
    policy_paths: Sequence[Path] = (),
) -> str | None:
    """Return a stable fingerprint for one module-layout target set."""
    tokens = [f'version:{CACHE_VERSION}']
    command_token = path_content_token(command_path, root=root)
    if command_token:
        tokens.append(f'command:{command_token}')
    if policy_paths and not append_path_content_tokens(
        tokens,
        sorted(path.resolve() for path in policy_paths),
        root=root,
        label='policy',
    ):
        return None
    if schema_path.exists() and not append_path_content_tokens(tokens, [schema_path], root=root):
        return None
    if schema:
        tokens.append('schema:loaded')
    if not append_path_content_tokens(
        tokens,
        sorted(path.resolve() for path in target_files),
        root=root,
    ):
        return None
    return fingerprint_tokens(tokens)


def compute_repo_state(
    root: Path,
    schema: Mapping[str, object],
    *,
    command_path: Path,
    schema_path: Path,
    policy_paths: Sequence[Path] = (),
    env: Mapping[str, str] | None = None,
) -> dict[str, str] | None:
    """Return a cheap repo-state summary for full module-layout cache hits."""
    return repo_state_scope(
        schema,
        command_path=command_path,
        schema_path=schema_path,
        policy_paths=policy_paths,
    ).compute(root, env=env)


def repo_state_scope(
    schema: Mapping[str, object],
    *,
    command_path: Path,
    schema_path: Path,
    policy_paths: Sequence[Path] = (),
) -> RepoStateScope:
    """Return the repo-state scope for one module-layout policy."""
    return RepoStateScope(
        path_globs=_schema_target_globs(schema),
        static_paths=(*tuple(policy_paths), command_path, schema_path),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _schema_target_globs(schema: Mapping[str, object]) -> Sequence[str]:
    targets = schema.get('targets', ())
    if not isinstance(targets, list):
        return ()
    globs = []
    for target in targets:
        target_mapping = mapping_or_empty(target)
        if not target_mapping:
            continue
        raw_paths = target_mapping.get('paths', ())
        if not isinstance(raw_paths, list):
            continue
        for raw_path in raw_paths:
            token = str(raw_path or '').strip()
            if token:
                globs.append(token)
    return tuple(globs)
