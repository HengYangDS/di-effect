"""Check plugin manifest schema consistency."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
import os
from pathlib import Path
from typing import List
from typing import Optional

from di_effect_cli.output import emit_line
from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from scripts._shared._bootstrap import bootstrap_script
from scripts._shared._script_utils import apply_sys_path
from scripts._shared._script_utils import repo_root

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
CACHE_ENV = 'DI_EFFECT_PLUGIN_MANIFEST_CACHE'
CACHE_PATH_ENV = 'DI_EFFECT_PLUGIN_MANIFEST_CACHE_PATH'
CACHE_VERSION = 1
DEFAULT_CACHE_PATH = Path('var/cache/plugin_manifest_schema.json')

# ============================================================================
# Helpers
# ============================================================================


def _append_error(errors: List[str], message: str) -> None:
    """Return append error."""
    errors.append(message)


def _check_schema(errors: List[str]) -> None:
    """Build check schema."""
    from di_effect_core.events.constants import EVENT_SCHEMA_VERSION
    from di_effect_core.hooks.plugins import manifest_schema
    from di_effect_core.hooks.plugins import manifest_schema_json

    schema = manifest_schema()
    if not isinstance(schema, dict):
        _append_error(errors, 'Schema must be a dict.')
        return
    required = set(schema.get('required', []))
    if 'name' not in required:
        _append_error(errors, 'Schema must require "name".')
    any_of = schema.get('anyOf', [])
    if not any_of:
        _append_error(errors, 'Schema must define anyOf for plugin_type/adapter_type.')
    properties = schema.get('properties', {})
    if not isinstance(properties, dict):
        _append_error(errors, 'Schema properties must be a dict.')
        return
    schema_version = properties.get('schema_version', {})
    enum_values = schema_version.get('enum') if isinstance(schema_version, dict) else None
    if enum_values is None or EVENT_SCHEMA_VERSION not in enum_values:
        _append_error(errors, 'Schema schema_version must include current EVENT_SCHEMA_VERSION.')
    try:
        json.loads(manifest_schema_json())
    except json.JSONDecodeError:
        _append_error(errors, 'Schema JSON must be valid.')


def _check_validation(errors: List[str]) -> None:
    """Return check validation."""
    from di_effect_core.hooks.plugins import Manifest
    from di_effect_core.hooks.plugins import validate_manifest_payload

    sample = Manifest(
        name='demo',
        plugin_type='cli',
        capabilities=('doctor.plan',),
        events=('di.*',),
        version='0.1.0',
    )
    if validate_manifest_payload(sample.to_dict()):
        _append_error(errors, 'Valid manifest payload should not produce errors.')
    invalid_errors = validate_manifest_payload(
        {'name': '', 'plugin_type': '', 'schema_version': 'bad', 'events': ['']}
    )
    if not invalid_errors:
        _append_error(errors, 'Invalid manifest payload should produce errors.')


def _resolve_cache_enabled() -> bool:
    """Return True when cache usage is enabled via environment."""
    raw = os.environ.get(CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cache_path(root: Path) -> Path:
    """Resolve the cache file path.

    Args:
        root: Repository root.

    Returns:
        Absolute cache file path.
    """
    raw = os.environ.get(CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CACHE_PATH).resolve()


def _cache_key() -> str:
    """Return the cache key for schema entries."""
    return 'plugin_manifest_schema'


def _load_cache(path: Path) -> dict:
    """Load cached entries from disk.

    Args:
        path: Cache file path.

    Returns:
        Cache entries dict (empty when missing or invalid).
    """
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    if payload.get('version') != CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cache(path: Path, entries: dict) -> None:
    """Write cache entries to disk.

    Args:
        path: Cache file path.
        entries: Cache entry mapping to persist.
    """
    payload = {'version': CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _append_stat_tokens(tokens: List[str], paths: List[Path]) -> bool:
    """Append file stat tokens for cache fingerprinting.

    Args:
        tokens: Token list to append to.
        paths: Paths to include in the fingerprint.

    Returns:
        True when all stats were read successfully.
    """
    for path in paths:
        try:
            stat = path.stat()
        except OSError:
            return False
        tokens.append('{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size))
    return True


def _compute_fingerprint(root: Path) -> Optional[str]:
    """Compute a fingerprint of schema-related inputs.

    Args:
        root: Repository root.

    Returns:
        SHA-256 fingerprint string, or None when unable to compute.
    """
    tokens = ['version:{0}'.format(CACHE_VERSION)]
    paths = [
        Path(__file__).resolve(),
        root / 'packages/di-effect-core/src/di_effect_core/hooks/plugins.py',
        root / 'packages/di-effect-core/src/di_effect_core/events/constants.py',
    ]
    if not _append_stat_tokens(tokens, paths):
        return None
    return hashlib.sha256('\n'.join(tokens).encode('utf-8')).hexdigest()


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    """Run the plugin manifest schema check."""
    apply_sys_path(SCRIPT_ROOT)
    root = repo_root()
    cache_enabled = _resolve_cache_enabled()
    cache_path = _resolve_cache_path(root) if cache_enabled else None
    cache_entries = _load_cache(cache_path) if cache_enabled and cache_path else None
    fingerprint = None
    if cache_entries is not None:
        fingerprint = _compute_fingerprint(root)
        if fingerprint:
            cached = cache_entries.get(_cache_key(), {})
            if cached.get('fingerprint') == fingerprint:
                emit_line('Plugin manifest schema cache hit; skipping.')
                return 0
    errors: List[str] = []
    _check_schema(errors)
    _check_validation(errors)
    if errors:
        emit_line('Plugin manifest schema check failed:')
        for message in errors:
            emit_line('- {0}'.format(message))
        return 1
    if cache_entries is not None and cache_path is not None and fingerprint:
        cache_entries[_cache_key()] = {'fingerprint': fingerprint}
        _save_cache(cache_path, cache_entries)
    emit_line('Plugin manifest schema check passed.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
