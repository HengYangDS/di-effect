"""CLI inventory cache kernel.

Responsibility: persist cache state for CLI discovery and docstring collection.
Usage: imported only by sibling inventory modules; tests may probe private cache helpers.
Boundary: cache IO only; no CLI entry construction.
"""

# ============================================================================
# Imports
# ============================================================================

import os
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import cast

from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_stdlib.config.loaders.formats.json.load import load_json_mapping
from di_effect_stdlib.config.loaders.formats.json.write import write_json_document
from di_effect_stdlib.io.paths import format_path
from di_effect_tooling.repo.paths.state.cache import cache_file_path

# ============================================================================
# Types and Constants
# ============================================================================

_CLI_COMMAND_CACHE_ENV = 'DI_EFFECT_CLI_COMMAND_CACHE'
_CLI_COMMAND_CACHE_PATH_ENV = 'DI_EFFECT_CLI_COMMAND_CACHE_PATH'
_CLI_COMMAND_CACHE_VERSION = 1
_DEFAULT_CLI_COMMAND_CACHE_PATH = cache_file_path('cli_commands.json')
_CLI_DOCSTRING_CACHE_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE'
_CLI_DOCSTRING_CACHE_PATH_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE_PATH'
_CLI_DOCSTRING_CACHE_VERSION = 1
_DEFAULT_CLI_DOCSTRING_CACHE_PATH = cache_file_path('cli_docstrings.json')

# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_docstring_cache(root: Path) -> Optional[dict]:
    if not _resolve_cli_docstring_cache_enabled():
        return None
    cache_path = _resolve_cli_docstring_cache_path(root)
    cache_entries = _load_cli_docstring_cache(cache_path)
    return {
        'root': root,
        'path': cache_path,
        'entries': cache_entries,
        'state': {'dirty': False},
        'keys': set(),
    }


def _finalize_docstring_cache(cache_ctx: Optional[dict]) -> None:
    if not cache_ctx:
        return
    entries = cache_ctx['entries']
    keys = cache_ctx['keys']
    if _prune_cli_docstring_cache(entries, keys):
        cache_ctx['state']['dirty'] = True
    if cache_ctx['state']['dirty']:
        _save_cli_docstring_cache(cache_ctx['path'], entries)


def _resolve_cli_docstring_cache_enabled() -> bool:
    raw = os.environ.get(_CLI_DOCSTRING_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cli_docstring_cache_path(root: Path) -> Path:
    raw = os.environ.get(_CLI_DOCSTRING_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / _DEFAULT_CLI_DOCSTRING_CACHE_PATH).resolve()


def _load_cli_docstring_cache(path: Optional[Path]) -> Dict[str, dict]:
    if path is None:
        return {}
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return {}
    if payload.get('version') != _CLI_DOCSTRING_CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return cast(Dict[str, dict], entries) if isinstance(entries, dict) else {}


def _save_cli_docstring_cache(path: Optional[Path], entries: Dict[str, dict]) -> None:
    if path is None:
        return
    payload = {'version': _CLI_DOCSTRING_CACHE_VERSION, 'entries': entries}
    write_json_document(
        path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _docstring_cache_get(path: Path, cache_ctx: Optional[dict]) -> Optional[str]:
    if not cache_ctx:
        return None
    root = cache_ctx['root']
    entries = cache_ctx['entries']
    cache_key = format_path(path, root)
    cache_ctx['keys'].add(cache_key)
    token = path_stat_token(path)
    if token is None:
        if cache_key in entries:
            entries.pop(cache_key, None)
            cache_ctx['state']['dirty'] = True
        return ''
    cached = entries.get(cache_key)
    if cached and cached.get('token') == token:
        return cached.get('docstring', '') or ''
    return None


def _docstring_cache_set(path: Path, docstring: str, cache_ctx: Optional[dict]) -> None:
    if not cache_ctx:
        return
    root = cache_ctx['root']
    entries = cache_ctx['entries']
    cache_key = format_path(path, root)
    cache_ctx['keys'].add(cache_key)
    token = path_stat_token(path)
    if token is None:
        if cache_key in entries:
            entries.pop(cache_key, None)
            cache_ctx['state']['dirty'] = True
        return
    entries[cache_key] = {'token': token, 'docstring': docstring}
    cache_ctx['state']['dirty'] = True


def _prune_cli_docstring_cache(entries: Dict[str, dict], keep_keys: set) -> bool:
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed


def _resolve_cli_command_cache_enabled() -> bool:
    raw = os.environ.get(_CLI_COMMAND_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cli_command_cache_path(root: Path) -> Path:
    raw = os.environ.get(_CLI_COMMAND_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / _DEFAULT_CLI_COMMAND_CACHE_PATH).resolve()


def _load_cli_command_cache(path: Optional[Path]) -> Dict[str, dict]:
    if path is None:
        return {}
    try:
        payload = load_json_mapping(path, encoding='utf-8')
    except (OSError, TypeError, ValueError):
        return {}
    if payload.get('version') != _CLI_COMMAND_CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return cast(Dict[str, dict], entries) if isinstance(entries, dict) else {}


def _save_cli_command_cache(path: Optional[Path], entries: Dict[str, dict]) -> None:
    if path is None:
        return
    payload = {'version': _CLI_COMMAND_CACHE_VERSION, 'entries': entries}
    write_json_document(
        path,
        payload,
        indent=2,
        sort_keys=True,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _prune_cli_command_cache(entries: Dict[str, dict], keep_keys: set) -> bool:
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed
