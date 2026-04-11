"""CLI inventory docstring helpers.

Responsibility: Cache and parse module docstrings for CLI inventory collection.
Usage: Import module_docstring or resolve_docstring_cache from cli.inventory.
Boundary: No CLI execution; reads source files and cache files only.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import json
import os
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.repo.paths.cache import cache_file_path
from di_effect_tooling.repo.paths.formatting import format_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'finalize_docstring_cache',
    'first_sentence',
    'module_docstring',
    'resolve_docstring_cache',
]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_DOCSTRING_CACHE_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE'
CLI_DOCSTRING_CACHE_PATH_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE_PATH'
CLI_DOCSTRING_CACHE_VERSION = 1
DEFAULT_CLI_DOCSTRING_CACHE_PATH = cache_file_path('cli_docstrings.json')

# ============================================================================
# Public API
# ============================================================================


def resolve_docstring_cache(root: Path) -> Optional[dict]:
    """Resolve the CLI docstring cache context.

    Args:
        root (Path): Repo root.

    Returns:
        Optional[dict]: Cache context or None when disabled.
    """
    return _resolve_docstring_cache(root)


def finalize_docstring_cache(cache_ctx: Optional[dict]) -> None:
    """Finalize the docstring cache by pruning and persisting.

    Args:
        cache_ctx (Optional[dict]): Docstring cache context.
    """
    _finalize_docstring_cache(cache_ctx)


def module_docstring(
    path: Path,
    *,
    cache_ctx: Optional[dict] = None,
) -> str:
    """Return the first sentence of the module docstring.

    Args:
        path (Path): Module file path.
        cache_ctx (Optional[dict]): Optional cache context.

    Returns:
        str: First sentence of the module docstring.
    """
    return _module_docstring(path, cache_ctx=cache_ctx)


def first_sentence(text: str) -> str:
    """Return the first sentence from text.

    Args:
        text (str): Text to scan.

    Returns:
        str: First sentence or full text when not found.
    """
    return _first_sentence(text)


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_docstring_cache(root: Path) -> Optional[dict]:
    """Resolve the CLI docstring cache context.

    Args:
        root (Path): Repo root.

    Returns:
        Optional[dict]: Cache context or None when disabled.
    """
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
    """Finalize the docstring cache by pruning and persisting.

    Args:
        cache_ctx (Optional[dict]): Docstring cache context.
    """
    if not cache_ctx:
        return
    entries = cache_ctx['entries']
    keys = cache_ctx['keys']
    if _prune_cli_docstring_cache(entries, keys):
        cache_ctx['state']['dirty'] = True
    if cache_ctx['state']['dirty']:
        _save_cli_docstring_cache(cache_ctx['path'], entries)


def _resolve_cli_docstring_cache_enabled() -> bool:
    """Return whether docstring caching is enabled.

    Returns:
        bool: True when caching is enabled.
    """
    raw = os.environ.get(CLI_DOCSTRING_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cli_docstring_cache_path(root: Path) -> Path:
    """Resolve the docstring cache path.

    Args:
        root (Path): Repo root.

    Returns:
        Path: Cache file path.
    """
    raw = os.environ.get(CLI_DOCSTRING_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CLI_DOCSTRING_CACHE_PATH).resolve()


def _load_cli_docstring_cache(path: Optional[Path]) -> Dict[str, dict]:
    """Load the docstring cache file.

    Args:
        path (Optional[Path]): Cache file path.

    Returns:
        Dict[str, dict]: Cache entries.
    """
    if path is None:
        return {}
    try:
        content = read_text(path, encoding='utf-8')
    except OSError:
        return {}
    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        return {}
    if payload.get('version') != CLI_DOCSTRING_CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cli_docstring_cache(path: Optional[Path], entries: Dict[str, dict]) -> None:
    """Persist the docstring cache file.

    Args:
        path (Optional[Path]): Cache file path.
        entries (Dict[str, dict]): Cache entries to write.
    """
    if path is None:
        return
    payload = {'version': CLI_DOCSTRING_CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _docstring_cache_get(path: Path, cache_ctx: Optional[dict]) -> Optional[str]:
    """Retrieve a cached docstring when available.

    Args:
        path (Path): Script path.
        cache_ctx (Optional[dict]): Cache context.

    Returns:
        Optional[str]: Cached docstring or None when unavailable.
    """
    if not cache_ctx:
        return None
    root = cache_ctx['root']
    entries = cache_ctx['entries']
    cache_key = format_path(path, root)
    cache_ctx['keys'].add(cache_key)
    token = _stat_token(path)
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
    """Store a docstring in the cache.

    Args:
        path (Path): Script path.
        docstring (str): Docstring to store.
        cache_ctx (Optional[dict]): Cache context.
    """
    if not cache_ctx:
        return
    root = cache_ctx['root']
    entries = cache_ctx['entries']
    cache_key = format_path(path, root)
    cache_ctx['keys'].add(cache_key)
    token = _stat_token(path)
    if token is None:
        if cache_key in entries:
            entries.pop(cache_key, None)
            cache_ctx['state']['dirty'] = True
        return
    entries[cache_key] = {'token': token, 'docstring': docstring}
    cache_ctx['state']['dirty'] = True


def _read_module_docstring(path: Path) -> str:
    """Return a module docstring without cache access.

    Args:
        path (Path): Module file path.

    Returns:
        str: First sentence of the module docstring.
    """
    try:
        text = read_text(path, encoding='utf-8-sig')
    except OSError:
        return ''
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return ''
    doc = ast.get_docstring(tree) or ''
    return _first_sentence(doc)


def _prune_cli_docstring_cache(entries: Dict[str, dict], keep_keys: set) -> bool:
    """Prune docstring cache entries not in the keep set.

    Args:
        entries (Dict[str, dict]): Cache entries to prune.
        keep_keys (set): Keys to retain.

    Returns:
        bool: True when entries were removed.
    """
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed


def _first_sentence(text: str) -> str:
    """Return the first sentence from text.

    Args:
        text (str): Text to scan.

    Returns:
        str: First sentence or full text when not found.
    """
    text = text.strip()
    if not text:
        return ''
    length = len(text)
    for idx, ch in enumerate(text):
        if ch not in {'.', '!', '?'}:
            continue
        if (
            ch == '.'
            and 0 < idx < length - 1
            and text[idx - 1].isdigit()
            and text[idx + 1].isdigit()
        ):
            continue
        if not _is_sentence_boundary(text, idx, length):
            continue
        return text[: idx + 1]
    return text


def _is_sentence_boundary(text: str, idx: int, length: int) -> bool:
    """Return whether punctuation at ``idx`` ends a sentence.

    Args:
        text (str): Source text.
        idx (int): Punctuation index in ``text``.
        length (int): Cached ``len(text)`` for boundary checks.

    Returns:
        bool: True when the punctuation should terminate the first sentence.
    """
    if idx >= length - 1:
        return True
    next_char = text[idx + 1]
    if next_char.isspace():
        return True
    if next_char in {'"', "'", ')', ']', '}'}:
        if idx + 2 >= length:
            return True
        return text[idx + 2].isspace()
    return False


def _module_docstring(
    path: Path,
    *,
    cache_ctx: Optional[dict] = None,
) -> str:
    """Return the module docstring with optional caching.

    Args:
        path (Path): Module file path.
        cache_ctx (Optional[dict]): Cache context.

    Returns:
        str: First sentence of the module docstring.
    """
    cached = _docstring_cache_get(path, cache_ctx)
    if cached is not None:
        return cached
    doc = _read_module_docstring(path)
    _docstring_cache_set(path, doc, cache_ctx)
    return doc


def _stat_token(path: Path) -> Optional[str]:
    """Return a stat token for cache invalidation.

    Args:
        path (Path): File path.

    Returns:
        Optional[str]: Stat token or None on error.
    """
    try:
        stat = path.stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size)
