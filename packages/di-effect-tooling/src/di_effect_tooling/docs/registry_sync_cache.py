"""Doc-registry sync cache primitives.

Responsibility: Fingerprint doc-registry sync inputs and persist success-only cache payloads.
Usage: Import from doc-registry sync checks to short-circuit repeated `--check` runs.
Boundary: Handles cache metadata only; it does not build or validate registry documents.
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

from di_effect_tooling.workflow.cache import load_cache_entries
from di_effect_tooling.workflow.cache import resolve_cache_enabled as workflow_resolve_cache_enabled
from di_effect_tooling.workflow.cache import resolve_cache_path as workflow_resolve_cache_path
from di_effect_tooling.workflow.cache import save_cache_entries

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'DOC_REGISTRY_SYNC_CACHE_ENV',
    'cache_key',
    'compute_fingerprint',
    'compute_output_fingerprints',
    'load_entries',
    'resolve_cache_enabled',
    'resolve_cache_path',
    'update_cache',
]

# ============================================================================
# Types and Constants
# ============================================================================

DOC_REGISTRY_SYNC_CACHE_ENV = 'DI_EFFECT_DOC_REGISTRY_SYNC_CACHE'
_DOC_REGISTRY_SYNC_CACHE_PATH_ENV = 'DI_EFFECT_DOC_REGISTRY_SYNC_CACHE_PATH'
_DOC_REGISTRY_SYNC_CACHE_VERSION = 1
_DOC_REGISTRY_SYNC_DEFAULT_CACHE_PATH = Path('var/cache/docs/doc_registry_sync.json')
_CACHE_INPUT_PATHS = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/control_plane.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/mdformat.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/docs/paths.py'),
)

# ============================================================================
# Public API
# ============================================================================


def resolve_cache_enabled() -> bool:
    """Return whether doc-registry sync cache is enabled."""
    return workflow_resolve_cache_enabled(
        value=None,
        env_name=DOC_REGISTRY_SYNC_CACHE_ENV,
        default=False,
    )


def resolve_cache_path(root: Path) -> Path:
    """Return the doc-registry sync cache path."""
    return workflow_resolve_cache_path(
        root=root,
        value=None,
        env_name=_DOC_REGISTRY_SYNC_CACHE_PATH_ENV,
        default_path=_DOC_REGISTRY_SYNC_DEFAULT_CACHE_PATH,
    )


def cache_key(
    *,
    registry_path: Path,
    registry_md_path: Path,
    source: str,
    prune: bool,
    scope_rel_paths: Sequence[str],
) -> str:
    """Return a stable cache key for one doc-registry check scope."""
    tokens = [
        'registry={0}'.format(_safe_resolve(registry_path).as_posix()),
        'registry_md={0}'.format(_safe_resolve(registry_md_path).as_posix()),
        'source={0}'.format(source),
        'prune={0}'.format(int(bool(prune))),
        *('scope={0}'.format(path) for path in sorted(set(scope_rel_paths))),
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
    """Return a fingerprint for one doc-registry check run."""
    tokens = [
        'source:{0}'.format(source),
        'prune:{0}'.format(int(bool(prune))),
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
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    missing_rel_paths = sorted(set(scope_rel_paths) - set(current_rel_paths))
    for rel_path in missing_rel_paths:
        tokens.append('missing:{0}'.format(rel_path))
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


def compute_output_fingerprints(paths: Sequence[Path]) -> Optional[Dict[str, str]]:
    """Return content fingerprints for output artifacts."""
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
    """Load cache entries for doc-registry sync."""
    return load_cache_entries(path, expected_version=_DOC_REGISTRY_SYNC_CACHE_VERSION)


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
    """Persist one successful doc-registry check cache entry."""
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
    save_cache_entries(
        path=cache_path,
        entries=cache_entries,
        version=_DOC_REGISTRY_SYNC_CACHE_VERSION,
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
    """Return cache input paths for one doc-registry check run."""
    inputs: List[Path] = []
    seen: Set[Path] = set()

    def _add(path: Path) -> None:
        resolved = _safe_resolve(path)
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


def _safe_resolve(path: Path) -> Path:
    """Resolve a path and fall back to the raw value when resolution fails."""
    try:
        return path.resolve()
    except OSError:
        return path
