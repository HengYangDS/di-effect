"""CLI runtime cache helper primitives.

Responsibility: Centralize cache env toggles, path resolution, and entry persistence.
Usage: import in CLI, docs, workflow, and policy surfaces that implement cache fingerprints.
Boundary: Handles cache metadata IO only; does not compute fingerprints.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Mapping
from typing import Optional

from di_effect_compat.runtime.attrs import frozen
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_compat.typing.dynamic import as_dynamic
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.constants.bools import STR_TO_BOOL
from di_effect_tooling.cli.runtime_support.entrypoint import typer
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CACHE_PATH_OPTION: DynamicValue = as_dynamic(
    typer.Option(
        None,
        '--cache-path',
        help='Cache file path override.',
    )
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class FingerprintCacheState:
    """Resolved cache state for one fingerprint-backed check run."""

    path: Optional[Path]
    entries: Optional[Dict[str, object]]
    fingerprint: Optional[str]
    hit: bool


def cache_option(help_text: str, *, default: Optional[bool] = None) -> DynamicValue:
    """Build the shared cache enable/disable CLI option with command-specific help."""
    return as_dynamic(
        typer.Option(
            default,
            '--cache/--no-cache',
            help=help_text,
        )
    )


def resolve_cache_enabled(*, value: Optional[bool], env_name: str, default: bool = False) -> bool:
    """Resolve cache enablement from CLI and environment values."""
    if value is not None:
        return bool(value)
    return _cache_env_value_enabled(os.environ.get(env_name), default=default)


def resolve_cache_path(
    *,
    root: Path,
    value: Optional[str],
    env_name: str,
    default_path: Path,
) -> Path:
    """Resolve cache file path from CLI override, env override, or default."""
    if value:
        return Path(value).expanduser().resolve()
    raw = os.environ.get(env_name)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / default_path).resolve()


def load_cache_entries(
    path: Optional[Path], *, expected_version: Optional[int] = None
) -> Dict[str, object]:
    """Load cache entries from a cache payload."""
    if path is None:
        return {}
    try:
        payload = mapping_or_empty(load_json_mapping(path, encoding='utf-8'))
    except (OSError, TypeError, ValueError):
        return {}
    if expected_version is not None and payload.get('version') != int(expected_version):
        return {}
    entries = payload.get('entries', {})
    return mapping_or_empty(entries)


def resolve_fingerprint_cache_state(
    *,
    root: Path,
    cache_env: str,
    cache_path_env: str,
    default_path: Path,
    version: int,
    key: str,
    fingerprint_provider: Callable[[], Optional[str]],
    value: Optional[bool] = None,
    path_value: Optional[str] = None,
    check_version: bool = True,
) -> FingerprintCacheState:
    """Resolve cache path, entries, fingerprint, and hit state for one check run."""
    if not resolve_cache_enabled(value=value, env_name=cache_env, default=False):
        return FingerprintCacheState(None, None, None, False)
    cache_path = resolve_cache_path(
        root=root,
        value=path_value,
        env_name=cache_path_env,
        default_path=default_path,
    )
    cache_entries = load_cache_entries(
        cache_path,
        expected_version=version if check_version else None,
    )
    fingerprint = fingerprint_provider()
    return FingerprintCacheState(
        cache_path,
        cache_entries,
        fingerprint,
        cache_entry_matches_fingerprint(cache_entries, key, fingerprint),
    )


def cache_entry_matches_fingerprint(
    entries: Mapping[str, object],
    key: str,
    fingerprint: Optional[str],
) -> bool:
    """Return whether one cache entry stores the current fingerprint."""
    cached = entries.get(key) if fingerprint else None
    if isinstance(cached, dict):
        return dict(cached).get('fingerprint') == fingerprint
    return False


def save_cache_entries(
    *,
    path: Optional[Path],
    entries: Dict[str, object],
    version: int,
) -> None:
    """Persist cache entries in the standard payload schema."""
    if path is None:
        return
    payload = {'version': int(version), 'entries': entries}
    write_json_document(
        path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def save_cache_fingerprint(
    *,
    path: Optional[Path],
    entries: Optional[Dict[str, object]],
    key: str,
    fingerprint: Optional[str],
    version: int,
    extra: Optional[Mapping[str, object]] = None,
) -> None:
    """Persist one successful fingerprint cache entry."""
    if path is None or entries is None or not fingerprint:
        return
    entry: Dict[str, object] = {'fingerprint': fingerprint}
    if extra:
        entry.update(dict(extra))
    entries[key] = entry
    save_cache_entries(path=path, entries=entries, version=version)


# ============================================================================
# Private Helpers
# ============================================================================


def _cache_env_value_enabled(raw: Optional[str], *, default: bool = False) -> bool:
    if raw is None:
        return default
    normalized = raw.strip().lower()
    if not normalized:
        return default
    return bool(STR_TO_BOOL.get(normalized, False))
