"""CLI inventory collection helpers.

Responsibility: Collect CLI entry metadata for docs and smoke checks.
Usage: Call build_cli_inventory or iter_cli_scripts in tooling scripts.
Boundary: No CLI execution; reads source files only.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import json
import os
import re
from concurrent.futures import CancelledError
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import as_completed
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.git.commands import git_ls_files
from di_effect_tooling.repo.layout import CLI_PACKAGE
from di_effect_tooling.repo.packages import package_module_path
from di_effect_tooling.repo.packages import package_src_paths
from di_effect_tooling.repo.paths.cache import cache_file_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CliEntry',
    'build_cli_inventory',
    'collect_cli_docstring_fingerprints',
    'is_cli_script',
    'iter_cli_module_paths',
    'iter_cli_scripts',
]

# ============================================================================
# Types and Constants
# ============================================================================

CLI_APP_RE = re.compile(r'\btyper\.Typer\b')
CLI_SCRIPT_CACHE_ENV = 'DI_EFFECT_CLI_SCRIPT_CACHE'
CLI_SCRIPT_CACHE_PATH_ENV = 'DI_EFFECT_CLI_SCRIPT_CACHE_PATH'
CLI_SCRIPT_CACHE_VERSION = 1
DEFAULT_CLI_SCRIPT_CACHE_PATH = cache_file_path('cli_scripts.json')
CLI_DOCSTRING_CACHE_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE'
CLI_DOCSTRING_CACHE_PATH_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE_PATH'
CLI_DOCSTRING_CACHE_VERSION = 1
DEFAULT_CLI_DOCSTRING_CACHE_PATH = cache_file_path('cli_docstrings.json')

EXTRA_CLI_MODULES = [
    {
        'module': 'di_effect_cli.agents.cli',
        'doc_module': 'di_effect_cli.agents.cli',
    },
    {
        'module': 'di_effect_tooling.mcp',
        'doc_module': 'di_effect_tooling.mcp.cli',
    },
    {
        'module': 'di_effect_tooling.mcp.servers.agents',
        'doc_module': 'di_effect_tooling.mcp.servers.agents',
    },
    {
        'module': 'di_effect_tooling.mcp.servers.runbook',
        'doc_module': 'di_effect_tooling.mcp.servers.runbook',
    },
    {
        'module': 'di_effect_tooling.mcp.servers.ssot',
        'doc_module': 'di_effect_tooling.mcp.servers.ssot',
    },
    {
        'module': 'di_effect_tooling.tools.likec4',
        'doc_module': 'di_effect_tooling.tools.likec4',
    },
]

# ============================================================================
# Public API
# ============================================================================


class CliEntry(object):
    """CLI command inventory entry."""

    __slots__ = ('command', 'purpose', 'source')

    def __init__(self, command: str, purpose: str, source: str) -> None:
        """Initialize a CLI entry.

        Args:
            command (str): CLI invocation string.
            purpose (str): Short purpose string.
            source (str): Source module path.
        """
        self.command = command
        self.purpose = purpose
        self.source = source


def iter_cli_scripts(root: Path) -> Iterable[Path]:
    """Yield CLI script paths from scripts/ and tools/.

    Args:
        root (Path): Repo root.

    Yields:
        Path: CLI script path.
    """
    candidates = git_ls_files(root, ['scripts', 'tools'], include_untracked=True) or []
    if not _resolve_cli_script_cache_enabled():
        yield from _iter_cli_scripts_uncached(root, candidates)
        return
    yield from _iter_cli_scripts_cached(root, candidates)


def iter_cli_module_paths(root: Path) -> Iterable[Path]:
    """Yield CLI module paths for package-based commands.

    Args:
        root (Path): Repo root.

    Yields:
        Path: Module file paths.
    """
    for spec in EXTRA_CLI_MODULES:
        doc_module = spec.get('doc_module') or spec.get('module', '')
        if not doc_module:
            continue
        path = _resolve_module_path(root, doc_module)
        if path is not None:
            yield path


def is_cli_script(path: Path) -> bool:
    """Return whether a path contains a CLI app definition.

    Args:
        path (Path): Script path to inspect.

    Returns:
        bool: True when a CLI app definition is detected.
    """
    return _is_cli_script(path)


def build_cli_inventory(root: Path) -> List[CliEntry]:
    """Build CLI inventory entries for documentation and checks.

    Args:
        root (Path): Repo root.

    Returns:
        List[CliEntry]: CLI inventory entries.
    """
    cli_paths = list(iter_cli_scripts(root))
    cache_ctx = _resolve_docstring_cache(root)
    entries = _collect_cli_entries(root, cli_paths, cache_ctx)
    _append_extra_entries(entries, root, cache_ctx)
    _append_doctor_entries(entries, root, cache_ctx)
    _finalize_docstring_cache(cache_ctx)
    entries.sort(key=lambda item: item.command)
    return entries


def collect_cli_docstring_fingerprints(root: Path) -> Optional[List[str]]:
    """Return docstring fingerprint tokens for CLI sources when cache enabled.

    Args:
        root (Path): Repo root.

    Returns:
        Optional[List[str]]: Fingerprint tokens or None when cache disabled.
    """
    cache_ctx = _resolve_docstring_cache(root)
    if cache_ctx is None:
        return None
    tokens: List[str] = []
    for path in iter_cli_scripts(root):
        doc = _module_docstring(path, cache_ctx=cache_ctx)
        digest = hashlib.sha256(doc.encode('utf-8')).hexdigest()
        tokens.append('{0}:{1}'.format(path.as_posix(), digest))
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if doctor_path.exists():
        doc = _module_docstring(doctor_path, cache_ctx=cache_ctx)
        digest = hashlib.sha256(doc.encode('utf-8')).hexdigest()
        tokens.append('{0}:{1}'.format(doctor_path.as_posix(), digest))
    for spec in EXTRA_CLI_MODULES:
        doc_module = spec.get('doc_module') or spec.get('module', '')
        if not doc_module:
            continue
        doc_path = _resolve_module_path(root, doc_module)
        if doc_path is None:
            continue
        doc = _module_docstring(doc_path, cache_ctx=cache_ctx)
        digest = hashlib.sha256(doc.encode('utf-8')).hexdigest()
        tokens.append('{0}:{1}'.format(doc_path.as_posix(), digest))
    _finalize_docstring_cache(cache_ctx)
    return tokens


# ============================================================================
# Private Helpers
# ============================================================================


def _iter_cli_scripts_uncached(root: Path, candidates: Iterable[Path]) -> Iterable[Path]:
    """Yield CLI script paths without caching.

    Args:
        root (Path): Repo root.
        candidates (Iterable[Path]): Candidate script paths.

    Yields:
        Path: CLI script path.

    Notes:
        Private helper.
    """
    for path in candidates:
        rel = path.relative_to(root)
        if rel.parts and rel.parts[0] == 'scripts' and rel.parts[1] == '_shared':
            continue
        if _is_cli_script(path):
            yield path


def _iter_cli_scripts_cached(root: Path, candidates: Iterable[Path]) -> Iterable[Path]:
    """Yield CLI script paths using a cache.

    Args:
        root (Path): Repo root.
        candidates (Iterable[Path]): Candidate script paths.

    Yields:
        Path: CLI script path.

    Notes:
        Private helper.
    """
    cache_path = _resolve_cli_script_cache_path(root)
    cache_entries = _load_cli_script_cache(cache_path)
    cache_keys = set()
    cache_dirty = False
    for path in candidates:
        rel = path.relative_to(root)
        if rel.parts and rel.parts[0] == 'scripts' and rel.parts[1] == '_shared':
            continue
        rel_key = rel.as_posix()
        cache_keys.add(rel_key)
        token = _stat_token(path)
        if token is None:
            if rel_key in cache_entries:
                cache_entries.pop(rel_key, None)
                cache_dirty = True
            continue
        cached = cache_entries.get(rel_key)
        if cached and cached.get('token') == token:
            is_cli = bool(cached.get('is_cli'))
        else:
            is_cli = _is_cli_script(path)
            cache_entries[rel_key] = {'token': token, 'is_cli': is_cli}
            cache_dirty = True
        if is_cli:
            yield path
    if _prune_cli_script_cache(cache_entries, cache_keys):
        cache_dirty = True
    if cache_dirty:
        _save_cli_script_cache(cache_path, cache_entries)


def _resolve_docstring_cache(root: Path) -> Optional[dict]:
    """Resolve the CLI docstring cache context.

    Args:
        root (Path): Repo root.

    Returns:
        Optional[dict]: Cache context or None when disabled.

    Notes:
        Private helper.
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


def _collect_cli_entries(
    root: Path,
    cli_paths: List[Path],
    cache_ctx: Optional[dict],
) -> List[CliEntry]:
    """Collect CLI entries for script paths.

    Args:
        root (Path): Repo root.
        cli_paths (List[Path]): CLI script paths.
        cache_ctx (Optional[dict]): Docstring cache context.

    Returns:
        List[CliEntry]: Collected CLI entries.

    Notes:
        Private helper.
    """
    entries: List[CliEntry] = []
    jobs = _resolve_jobs(len(cli_paths))
    if jobs > 1:
        results: List[Tuple[int, Optional[CliEntry]]] = []
        with ThreadPoolExecutor(max_workers=jobs) as executor:
            future_map = {
                executor.submit(_entry_from_path, root, path, cache_ctx): idx
                for idx, path in enumerate(cli_paths)
            }
            for future in as_completed(future_map):
                idx = future_map[future]
                entry: Optional[CliEntry]
                try:
                    exc = future.exception()
                except CancelledError:
                    entry = None
                else:
                    entry = None if exc is not None else future.result()
                results.append((idx, entry))
        for _, entry in sorted(results, key=lambda item: item[0]):
            if entry is not None:
                entries.append(entry)
        return entries
    for path in cli_paths:
        entry = _entry_from_path(root, path, cache_ctx)
        if entry is not None:
            entries.append(entry)
    return entries


def _append_doctor_entries(entries: List[CliEntry], root: Path, cache_ctx: Optional[dict]) -> None:
    """Append CLI doctor entries to the inventory.

    Args:
        entries (List[CliEntry]): Inventory list to mutate.
        root (Path): Repo root.
        cache_ctx (Optional[dict]): Docstring cache context.

    Notes:
        Private helper.
    """
    doctor_path = package_module_path(CLI_PACKAGE, root) / 'doctor.py'
    if not doctor_path.exists():
        return
    purpose = _module_docstring(doctor_path, cache_ctx=cache_ctx)
    entries.append(
        CliEntry(command='di-effect doctor', purpose=purpose, source='di_effect_cli.doctor')
    )
    entries.append(
        CliEntry(
            command='di-effect init',
            purpose='Scaffold CLI config, plugins, and completions.',
            source='di_effect_cli.doctor',
        )
    )


def _append_extra_entries(entries: List[CliEntry], root: Path, cache_ctx: Optional[dict]) -> None:
    """Append extra CLI entries for package-based commands.

    Args:
        entries (List[CliEntry]): Inventory entries to append to.
        root (Path): Repo root path.
        cache_ctx (Optional[dict]): Optional docstring cache context.

    Notes:
        Private helper.
    """
    existing = {entry.command for entry in entries}
    for spec in EXTRA_CLI_MODULES:
        entry = _entry_from_module(root, spec, cache_ctx)
        if entry is None or entry.command in existing:
            continue
        entries.append(entry)
        existing.add(entry.command)


def _finalize_docstring_cache(cache_ctx: Optional[dict]) -> None:
    """Finalize the docstring cache by pruning and persisting.

    Args:
        cache_ctx (Optional[dict]): Docstring cache context.

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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

    Notes:
        Private helper.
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


def _docstring_cache_key(path: Path, root: Path) -> str:
    """Build the cache key for a path.

    Args:
        path (Path): Script path.
        root (Path): Repo root.

    Returns:
        str: Cache key string.

    Notes:
        Private helper.
    """
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _docstring_cache_get(path: Path, cache_ctx: Optional[dict]) -> Optional[str]:
    """Retrieve a cached docstring when available.

    Args:
        path (Path): Script path.
        cache_ctx (Optional[dict]): Cache context.

    Returns:
        Optional[str]: Cached docstring or None when unavailable.

    Notes:
        Private helper.
    """
    if not cache_ctx:
        return None
    root = cache_ctx['root']
    entries = cache_ctx['entries']
    cache_key = _docstring_cache_key(path, root)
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

    Notes:
        Private helper.
    """
    if not cache_ctx:
        return
    root = cache_ctx['root']
    entries = cache_ctx['entries']
    cache_key = _docstring_cache_key(path, root)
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
    """Return module docstring without cache.

    Args:
        path (Path): Module file path.

    Returns:
        str: First sentence of the module docstring.

    Notes:
        Private helper.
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

    Notes:
        Private helper.
    """
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed


def _resolve_cli_script_cache_enabled() -> bool:
    """Return whether CLI script caching is enabled.

    Returns:
        bool: True when caching is enabled.

    Notes:
        Private helper.
    """
    raw = os.environ.get(CLI_SCRIPT_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cli_script_cache_path(root: Path) -> Path:
    """Resolve the CLI script cache path.

    Args:
        root (Path): Repo root.

    Returns:
        Path: Cache file path.

    Notes:
        Private helper.
    """
    raw = os.environ.get(CLI_SCRIPT_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CLI_SCRIPT_CACHE_PATH).resolve()


def _load_cli_script_cache(path: Optional[Path]) -> Dict[str, dict]:
    """Load the CLI script cache file.

    Args:
        path (Optional[Path]): Cache file path.

    Returns:
        Dict[str, dict]: Cache entries.

    Notes:
        Private helper.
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
    if payload.get('version') != CLI_SCRIPT_CACHE_VERSION:
        return {}
    entries = payload.get('entries', {})
    return entries if isinstance(entries, dict) else {}


def _save_cli_script_cache(path: Optional[Path], entries: Dict[str, dict]) -> None:
    """Persist the CLI script cache file.

    Args:
        path (Optional[Path]): Cache file path.
        entries (Dict[str, dict]): Cache entries to write.

    Notes:
        Private helper.
    """
    if path is None:
        return
    payload = {'version': CLI_SCRIPT_CACHE_VERSION, 'entries': entries}
    write_text(
        path,
        json.dumps(payload, indent=2, sort_keys=True) + '\n',
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _stat_token(path: Path) -> Optional[str]:
    """Return a stat token for cache invalidation.

    Args:
        path (Path): File path.

    Returns:
        Optional[str]: Stat token or None on error.

    Notes:
        Private helper.
    """
    try:
        stat = path.stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size)


def _prune_cli_script_cache(entries: Dict[str, dict], keep_keys: set) -> bool:
    """Prune script cache entries not in the keep set.

    Args:
        entries (Dict[str, dict]): Cache entries to prune.
        keep_keys (set): Keys to retain.

    Returns:
        bool: True when entries were removed.

    Notes:
        Private helper.
    """
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed


def _is_cli_script(path: Path) -> bool:
    """Return whether a path contains a CLI app definition.

    Args:
        path (Path): Script path.

    Returns:
        bool: True when a CLI app definition is detected.

    Notes:
        Private helper.
    """
    try:
        text = read_text(path, encoding='utf-8-sig')
    except OSError:
        return False
    return CLI_APP_RE.search(text) is not None


def _first_sentence(text: str) -> str:
    """Return the first sentence from text.

    Args:
        text (str): Text to scan.

    Returns:
        str: First sentence or full text when not found.

    Notes:
        Private helper.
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
        return text[: idx + 1]
    return text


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

    Notes:
        Private helper.
    """
    cached = _docstring_cache_get(path, cache_ctx)
    if cached is not None:
        return cached
    doc = _read_module_docstring(path)
    _docstring_cache_set(path, doc, cache_ctx)
    return doc


def _entry_from_path(
    root: Path,
    path: Path,
    cache_ctx: Optional[dict],
) -> Optional[CliEntry]:
    """Build a CLI entry from a script path.

    Args:
        root (Path): Repo root.
        path (Path): Script path.
        cache_ctx (Optional[dict]): Docstring cache context.

    Returns:
        Optional[CliEntry]: CLI entry or None on error.

    Notes:
        Private helper.
    """
    rel = path.relative_to(root).as_posix()
    purpose = _module_docstring(path, cache_ctx=cache_ctx)
    module = path.relative_to(root).with_suffix('').as_posix().replace('/', '.')
    command = f'python -m {module}'
    return CliEntry(command=command, purpose=purpose, source=rel)


def _entry_from_module(
    root: Path,
    spec: Dict[str, str],
    cache_ctx: Optional[dict],
) -> Optional[CliEntry]:
    """Build a CLI entry for a package module.

    Args:
        root (Path): Repo root path.
        spec (Dict[str, str]): Module spec with module/doc_module keys.
        cache_ctx (Optional[dict]): Optional docstring cache context.

    Returns:
        Optional[CliEntry]: CLI entry for the module when available.

    Notes:
        Private helper.
    """
    module = spec.get('module')
    if not module:
        return None
    doc_module = spec.get('doc_module') or module
    doc_path = _resolve_module_path(root, doc_module)
    if doc_path is None:
        return None
    purpose = _module_docstring(doc_path, cache_ctx=cache_ctx)
    source = _format_source_path(doc_path, root)
    return CliEntry(command='python -m {0}'.format(module), purpose=purpose, source=source)


def _resolve_module_path(root: Path, module: str) -> Optional[Path]:
    """Resolve a module import path to a repo file path.

    Args:
        root (Path): Repo root path.
        module (str): Module import path.

    Returns:
        Optional[Path]: Resolved module path when present.

    Notes:
        Private helper.
    """
    rel = Path(*module.split('.')).with_suffix('.py')
    for src in package_src_paths(root):
        candidate = src / rel
        if candidate.exists():
            return candidate
    return None


def _format_source_path(path: Path, root: Path) -> str:
    """Return a repo-relative path when possible.

    Args:
        path (Path): Path to format.
        root (Path): Repo root path.

    Returns:
        str: Repo-relative path when possible.

    Notes:
        Private helper.
    """
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _resolve_jobs(entry_count: int) -> int:
    """Resolve worker count for inventory collection.

    Args:
        entry_count (int): Number of entries to process.

    Returns:
        int: Worker count.

    Notes:
        Private helper.
    """
    if entry_count <= 1:
        return 1
    env_jobs = os.environ.get('DI_EFFECT_CLI_INVENTORY_JOBS')
    if env_jobs:
        try:
            requested = int(env_jobs)
        except ValueError:
            requested = None
    else:
        requested = None
    if requested is None:
        cpu_count = os.cpu_count() or 1
        requested = min(cpu_count, 4)
    requested = max(requested, 1)
    return min(requested, entry_count)
