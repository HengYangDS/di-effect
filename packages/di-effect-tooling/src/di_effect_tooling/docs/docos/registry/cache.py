"""DocOS registry sync cache primitives.

Responsibility: fingerprint registry-sync inputs and persist success-only check cache payloads.
Usage: import from DocOS registry sync orchestration.
Boundary: cache metadata only; document discovery and materialization live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Set

import di_effect_tooling.cli.runtime_support.cache as workflow_cache
from di_effect_stdlib.io.paths import safe_resolve

# ============================================================================
# Types and Constants
# ============================================================================

DOC_REGISTRY_SYNC_CACHE_ENV = 'DI_EFFECT_DOC_REGISTRY_SYNC_CACHE'
DOC_REGISTRY_SYNC_CACHE_PATH_ENV = 'DI_EFFECT_DOC_REGISTRY_SYNC_CACHE_PATH'
DOC_REGISTRY_SYNC_DEFAULT_CACHE_PATH = Path('var/cache/docs/doc_registry_sync.json')
DOC_REGISTRY_SYNC_CACHE_VERSION = 1
_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/docos/control_plane.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/documents.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/render.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/sync.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/mdformat.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/runtime/paths.py'),
)

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_enabled() -> bool:
    """Return whether registry-sync cache probing is enabled."""
    return workflow_cache.resolve_cache_enabled(
        value=None,
        env_name=DOC_REGISTRY_SYNC_CACHE_ENV,
        default=False,
    )


def resolve_cache_path(root: Path) -> Path:
    """Return the concrete registry-sync cache path."""
    return workflow_cache.resolve_cache_path(
        root=root,
        value=None,
        env_name=DOC_REGISTRY_SYNC_CACHE_PATH_ENV,
        default_path=DOC_REGISTRY_SYNC_DEFAULT_CACHE_PATH,
    )


def cache_key(
    *,
    registry_path: Path,
    registry_md_path: Path,
    source: str,
    prune: bool,
    scope_rel_paths: Sequence[str],
) -> str:
    """Return a stable cache key for one registry sync scope."""
    tokens = [
        f'registry={safe_resolve(registry_path).as_posix()}',
        f'registry_md={safe_resolve(registry_md_path).as_posix()}',
        f'source={source}',
        f'prune={int(bool(prune))}',
        *(f'scope={path}' for path in sorted(set(scope_rel_paths))),
    ]
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def compute_fingerprint(
    root: Path,
    *,
    current_paths: Sequence[Path],
    scope_rel_paths: Sequence[str],
    current_rel_paths: Set[str],
    taxonomy_path: Path,
    redirects_path: Path,
    registry_md_input_path: Optional[Path],
    source: str,
    prune: bool,
) -> Optional[str]:
    """Return a fingerprint for current registry-sync inputs."""
    tokens = [
        f'source:{source}',
        f'prune:{int(bool(prune))}',
    ]
    for path in _iter_cache_input_paths(
        root,
        current_paths=current_paths,
        taxonomy_path=taxonomy_path,
        redirects_path=redirects_path,
        registry_md_input_path=registry_md_input_path,
    ):
        try:
            stat = path.stat()
        except OSError:
            return None
        tokens.append(f'{path.as_posix()}:{stat.st_mtime_ns}:{stat.st_size}')
    missing_rel_paths = sorted(set(scope_rel_paths) - set(current_rel_paths))
    for rel_path in missing_rel_paths:
        tokens.append(f'missing:{rel_path}')
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def compute_output_fingerprints(paths: Sequence[Path]) -> Optional[Dict[str, str]]:
    """Return content fingerprints for output artifacts, or None when any output is missing."""
    fingerprints: Dict[str, str] = {}
    for path in paths:
        if not path.is_file():
            return None
        try:
            data = path.read_bytes()
        except OSError:
            return None
        fingerprints[path.as_posix()] = hashlib.sha256(data).hexdigest()
    return fingerprints


def load_entries(path: Path) -> Dict[str, object]:
    """Load registry-sync cache entries."""
    return workflow_cache.load_cache_entries(path, expected_version=DOC_REGISTRY_SYNC_CACHE_VERSION)


def update_cache(
    cache_path: Path,
    cache_entries: dict,
    *,
    registry_path: Path,
    registry_md_path: Path,
    source: str,
    prune: bool,
    scope_rel_paths: Sequence[str],
    fingerprint: str,
    output_fingerprints: Dict[str, str],
) -> None:
    """Persist one successful registry-sync cache entry."""
    cache_entries[
        cache_key(
            registry_path=registry_path,
            registry_md_path=registry_md_path,
            source=source,
            prune=prune,
            scope_rel_paths=scope_rel_paths,
        )
    ] = {
        'fingerprint': fingerprint,
        'outputs': dict(output_fingerprints),
    }
    workflow_cache.save_cache_entries(
        path=cache_path,
        entries=cache_entries,
        version=DOC_REGISTRY_SYNC_CACHE_VERSION,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_cache_input_paths(
    root: Path,
    *,
    current_paths: Sequence[Path],
    taxonomy_path: Path,
    redirects_path: Path,
    registry_md_input_path: Optional[Path],
) -> List[Path]:
    inputs: List[Path] = []
    seen: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = safe_resolve(path)
        if resolved in seen:
            return
        seen.add(resolved)
        inputs.append(resolved)

    for path in current_paths:
        _add(path)
    _add(taxonomy_path)
    if redirects_path.is_file():
        _add(redirects_path)
    if registry_md_input_path is not None and registry_md_input_path.is_file():
        _add(registry_md_input_path)
    for rel_path in _CACHE_INPUT_PATHS:
        candidate = root / rel_path
        if candidate.is_file():
            _add(candidate)
    _add(Path(__file__))
    return sorted(inputs)
