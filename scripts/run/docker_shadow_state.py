"""Shadow workspace state helpers.

Responsibility: persist reusable shadow metadata and docker container cache records.
Usage: imported by `scripts.run.docker_shadow_materialization` and `scripts.run.run_docker_shadow_exec`.
Boundary: filesystem-backed state helpers only; no git or process execution.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Set

from di_effect_stdlib.config.loaders.files import load_optional_json_mapping
from di_effect_stdlib.config.loaders.files import write_json_document

# ============================================================================
# Config
# ============================================================================

_SHADOW_STATE_ROOT_RELATIVE = Path('var') / 'tools' / 'autonomous' / 'cache' / 'docker-shadow'
_DOCKER_CONTAINER_CACHE_ROOT_RELATIVE = _SHADOW_STATE_ROOT_RELATIVE / 'containers'
_SHADOW_STATE_SCHEMA_VERSION = 2

# ============================================================================
# Helpers
# ============================================================================


def _empty_shadow_state() -> Dict[str, object]:
    """Return the normalized empty state payload for one shadow root."""
    return {
        'schema_version': _SHADOW_STATE_SCHEMA_VERSION,
        'head': '',
        'dirty_paths': [],
        'docker_container_id': '',
        'docker_source_objects_dir': '',
        'docker_alternates_target': '',
    }


def _normalize_dirty_paths(dirty_paths: Sequence[str]) -> List[str]:
    """Return one stable deduplicated dirty-path list."""
    normalized: List[str] = []
    seen: Set[str] = set()
    for item in dirty_paths:
        token = str(item or '').strip().replace('\\', '/')
        if not token or token in seen:
            continue
        seen.add(token)
        normalized.append(token)
    return normalized


def _shadow_state_path(root: Path, *, shadow_root: str) -> Path:
    """Return the host-side metadata path used for one persistent shadow root."""
    token = hashlib.sha256(str(shadow_root or '').strip().encode('utf-8')).hexdigest()[:16]
    return root / _SHADOW_STATE_ROOT_RELATIVE / ('{0}.json'.format(token))


def _load_shadow_state(root: Path, *, shadow_root: str) -> Dict[str, object]:
    """Load shadow metadata when present and return a normalized payload."""
    path = _shadow_state_path(root, shadow_root=shadow_root)
    try:
        raw = load_optional_json_mapping(path)
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return _empty_shadow_state()
    return {
        'schema_version': int(raw.get('schema_version') or _SHADOW_STATE_SCHEMA_VERSION),
        'head': str(raw.get('head') or '').strip(),
        'dirty_paths': _normalize_dirty_paths(raw.get('dirty_paths', [])),
        'docker_container_id': str(raw.get('docker_container_id') or '').strip(),
        'docker_source_objects_dir': str(raw.get('docker_source_objects_dir') or '').strip(),
        'docker_alternates_target': str(raw.get('docker_alternates_target') or '').strip(),
    }


def _write_shadow_state(
    root: Path,
    *,
    shadow_root: str,
    head: str,
    dirty_paths: Sequence[str],
    docker_container_id: str = '',
    docker_source_objects_dir: str = '',
    docker_alternates_target: str = '',
) -> None:
    """Persist normalized host-side metadata for one reusable shadow root."""
    path = _shadow_state_path(root, shadow_root=shadow_root)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        path,
        {
                        'schema_version': _SHADOW_STATE_SCHEMA_VERSION,
                        'head': str(head or '').strip(),
                        'dirty_paths': _normalize_dirty_paths(dirty_paths),
                        'docker_container_id': str(docker_container_id or '').strip(),
                        'docker_source_objects_dir': str(docker_source_objects_dir or '').strip(),
                        'docker_alternates_target': str(docker_alternates_target or '').strip(),
                    },
        indent=2,
        encoding='utf-8',
    )


def _delete_shadow_state(root: Path, *, shadow_root: str) -> None:
    """Remove host-side metadata for one reusable shadow root when it exists."""
    try:
        _shadow_state_path(root, shadow_root=shadow_root).unlink()
    except FileNotFoundError:
        return


def _docker_container_cache_path(root: Path, *, container_id: str) -> Path:
    """Return the host-side cache path for one running Docker container id."""
    token = hashlib.sha256(str(container_id or '').strip().encode('utf-8')).hexdigest()[:16]
    return root / _DOCKER_CONTAINER_CACHE_ROOT_RELATIVE / ('{0}.json'.format(token))


def _load_docker_container_cache(root: Path, *, container_id: str) -> Dict[str, str]:
    """Load cached Docker container metadata when present."""
    try:
        raw = load_optional_json_mapping(_docker_container_cache_path(root, container_id=container_id))
    except (OSError, TypeError, UnicodeDecodeError, ValueError):
        return {'source_objects_dir': ''}
    return {'source_objects_dir': str(raw.get('source_objects_dir') or '').strip()}


def _write_docker_container_cache(
    root: Path,
    *,
    container_id: str,
    source_objects_dir: str,
) -> None:
    """Persist cached Docker container metadata for one running container id."""
    path = _docker_container_cache_path(root, container_id=container_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document(
        path,
        {'source_objects_dir': str(source_objects_dir or '').strip()},
        indent=2,
        encoding='utf-8',
    )


def _state_cached_docker_objects_dir(
    state: Dict[str, object],
    *,
    container_id: str,
) -> str:
    """Return cached docker object-store path when it still matches one container."""
    cached_container_id = str(state.get('docker_container_id') or '').strip()
    cached_objects_dir = str(state.get('docker_source_objects_dir') or '').strip()
    if not cached_container_id or not cached_objects_dir:
        return ''
    if cached_container_id != str(container_id or '').strip():
        return ''
    return cached_objects_dir


def _state_matches_docker_alternates(
    state: Dict[str, object],
    *,
    container_id: str,
    source_objects_dir: str,
) -> bool:
    """Return whether one shadow state already targets the current docker object store."""
    cached_container_id = str(state.get('docker_container_id') or '').strip()
    cached_alternates_target = str(state.get('docker_alternates_target') or '').strip()
    current_target = str(source_objects_dir or '').strip()
    if not cached_container_id or not current_target:
        return False
    return (
        cached_container_id == str(container_id or '').strip()
        and cached_alternates_target == current_target
    )
