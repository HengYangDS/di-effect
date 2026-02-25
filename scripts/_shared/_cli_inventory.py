"""Collect CLI inventory for docs and smoke checks."""

# ============================================================================
# Imports
# ============================================================================

import ast
import hashlib
import json
import os
import re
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

from ._git_utils import git_ls_files
from ._script_utils import CLI_PACKAGE
from ._script_utils import package_module_path

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'CliEntry',
    'build_cli_inventory',
    'collect_cli_docstring_fingerprints',
    'is_cli_script',
    'iter_cli_scripts',
]

# ============================================================================
# Config
# ============================================================================

CLI_APP_RE = re.compile(r'\btyper\.Typer\b')
CLI_SCRIPT_CACHE_ENV = 'DI_EFFECT_CLI_SCRIPT_CACHE'
CLI_SCRIPT_CACHE_PATH_ENV = 'DI_EFFECT_CLI_SCRIPT_CACHE_PATH'
CLI_SCRIPT_CACHE_VERSION = 1
DEFAULT_CLI_SCRIPT_CACHE_PATH = Path('var/cache/cli_scripts.json')
CLI_DOCSTRING_CACHE_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE'
CLI_DOCSTRING_CACHE_PATH_ENV = 'DI_EFFECT_CLI_DOCSTRING_CACHE_PATH'
CLI_DOCSTRING_CACHE_VERSION = 1
DEFAULT_CLI_DOCSTRING_CACHE_PATH = Path('var/cache/cli_docstrings.json')

# ============================================================================
# Public API
# ============================================================================


class CliEntry(object):
    __slots__ = ('command', 'purpose', 'source')

    def __init__(self, command: str, purpose: str, source: str) -> None:
        self.command = command
        self.purpose = purpose
        self.source = source


def iter_cli_scripts(root: Path) -> Iterable[Path]:
    candidates = git_ls_files(root, ['scripts', 'tools'], include_untracked=True) or []
    if not _resolve_cli_script_cache_enabled():
        yield from _iter_cli_scripts_uncached(root, candidates)
        return
    yield from _iter_cli_scripts_cached(root, candidates)


def is_cli_script(path: Path) -> bool:
    """Return whether a path contains a CLI app definition."""
    return _is_cli_script(path)


def build_cli_inventory(root: Path) -> List[CliEntry]:
    cli_paths = list(iter_cli_scripts(root))
    cache_ctx = _resolve_docstring_cache(root)
    entries = _collect_cli_entries(root, cli_paths, cache_ctx)
    _append_doctor_entries(entries, root, cache_ctx)
    _finalize_docstring_cache(cache_ctx)
    entries.sort(key=lambda item: item.command)
    return entries


def collect_cli_docstring_fingerprints(root: Path) -> Optional[List[str]]:
    """Return docstring fingerprint tokens for CLI sources when cache enabled."""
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
    _finalize_docstring_cache(cache_ctx)
    return tokens


# ============================================================================
# Helpers
# ============================================================================


def _iter_cli_scripts_uncached(root: Path, candidates: Iterable[Path]) -> Iterable[Path]:
    for path in candidates:
        rel = path.relative_to(root)
        if rel.parts and rel.parts[0] == 'scripts' and rel.parts[1] == '_shared':
            continue
        if _is_cli_script(path):
            yield path


def _iter_cli_scripts_cached(root: Path, candidates: Iterable[Path]) -> Iterable[Path]:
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
                try:
                    entry = future.result()
                except Exception:
                    entry = None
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
    raw = os.environ.get(CLI_DOCSTRING_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cli_docstring_cache_path(root: Path) -> Path:
    raw = os.environ.get(CLI_DOCSTRING_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CLI_DOCSTRING_CACHE_PATH).resolve()


def _load_cli_docstring_cache(path: Optional[Path]) -> Dict[str, dict]:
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
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _docstring_cache_get(path: Path, cache_ctx: Optional[dict]) -> Optional[str]:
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
    """Return module docstring without cache."""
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
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed


def _resolve_cli_script_cache_enabled() -> bool:
    raw = os.environ.get(CLI_SCRIPT_CACHE_ENV)
    if raw is None:
        return False
    return raw.strip().lower() in {'1', 'true', 'yes', 'y', 'on'}


def _resolve_cli_script_cache_path(root: Path) -> Path:
    raw = os.environ.get(CLI_SCRIPT_CACHE_PATH_ENV)
    if raw:
        return Path(raw).expanduser().resolve()
    return (root / DEFAULT_CLI_SCRIPT_CACHE_PATH).resolve()


def _load_cli_script_cache(path: Optional[Path]) -> Dict[str, dict]:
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
    try:
        stat = path.stat()
    except OSError:
        return None
    return '{0}:{1}:{2}'.format(path.as_posix(), stat.st_mtime_ns, stat.st_size)


def _prune_cli_script_cache(entries: Dict[str, dict], keep_keys: set) -> bool:
    removed = False
    for key in list(entries):
        if key not in keep_keys:
            entries.pop(key, None)
            removed = True
    return removed


def _is_cli_script(path: Path) -> bool:
    """Return whether cli script."""
    try:
        text = read_text(path, encoding='utf-8-sig')
    except OSError:
        return False
    return CLI_APP_RE.search(text) is not None


def _first_sentence(text: str) -> str:
    """Return first sentence."""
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
    """Return module docstring."""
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
    rel = path.relative_to(root).as_posix()
    purpose = _module_docstring(path, cache_ctx=cache_ctx)
    module = path.relative_to(root).with_suffix('').as_posix().replace('/', '.')
    command = f'python -m {module}'
    return CliEntry(command=command, purpose=purpose, source=rel)


def _resolve_jobs(entry_count: int) -> int:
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
