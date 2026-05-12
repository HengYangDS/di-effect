"""CLI inventory discovery helpers.

Responsibility: discover tracked CLI source files and canonicalize their public module tokens.
Usage: import from CLI checks, completion generation, and inventory builders.
Boundary: source discovery only; command-plane and extra module specs live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Iterable
from typing import Optional

from di_effect_core.runtime.fingerprints.filesystem import path_stat_token
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.cli.metadata.inventory.cache import _load_cli_command_cache
from di_effect_tooling.cli.metadata.inventory.cache import _prune_cli_command_cache
from di_effect_tooling.cli.metadata.inventory.cache import _resolve_cli_command_cache_enabled
from di_effect_tooling.cli.metadata.inventory.cache import _resolve_cli_command_cache_path
from di_effect_tooling.cli.metadata.inventory.cache import _save_cli_command_cache
from di_effect_tooling.git.commands.files import git_ls_files
from di_effect_tooling.repo.python_ast.resolution.literals import is_literal_value

# ============================================================================
# Types and Constants
# ============================================================================

_CLI_APP_RE = re.compile(r'^app\s*=\s*(?:typer\.)?Typer\(', re.MULTILINE)
_PACKAGE_DOCSTRING_PEER_NAMES = ('main.py', '_cli.py')
_PACKAGE_SRC_ROOT_PART_COUNT = 4

# ============================================================================
# Public API
# ============================================================================


def iter_cli_command_sources(root: Path) -> Iterable[Path]:
    """Yield CLI source paths from tracked repo command trees."""
    candidates = git_ls_files(root, ['packages'], include_untracked=True) or []
    if not _resolve_cli_command_cache_enabled():
        yield from _iter_cli_command_sources_uncached(root, candidates)
        return
    yield from _iter_cli_command_sources_cached(root, candidates)


def is_cli_command_source(path: Path) -> bool:
    """Return whether a source file defines a CLI entrypoint boundary."""
    try:
        text = read_text(path, encoding='utf-8')
    except OSError:
        return False
    if _CLI_APP_RE.search(text) is not None:
        return True
    return _has_main_entrypoint(text)


def is_completion_cli_command_source(path: Path) -> bool:
    """Return whether a source file defines a completion-capable CLI app surface."""
    try:
        text = read_text(path, encoding='utf-8')
    except OSError:
        return False
    return _has_completion_cli_app(text)


# CLI inventory canonicalization helpers.


def canonical_cli_command_module(root: Path, path: Path) -> str:
    """Return the canonical dotted module token for one CLI source path."""
    package_src_root = _package_src_root(root, path)
    command_root = package_src_root or root
    if path.name == '__main__.py':
        return path.parent.relative_to(command_root).as_posix().replace('/', '.')
    return path.relative_to(command_root).with_suffix('').as_posix().replace('/', '.')


def canonical_cli_inventory_source(path: Path) -> Path:
    """Return the source path that best represents one canonical CLI surface."""
    return path


def canonical_cli_docstring_source(path: Path) -> Path:
    """Return the path that best describes one canonical CLI surface."""
    if path.name == '__main__.py':
        for peer_name in _PACKAGE_DOCSTRING_PEER_NAMES:
            peer = path.with_name(peer_name)
            if peer.is_file():
                return peer
    return path


def is_noncanonical_cli_surface(path: Path) -> bool:
    """Return whether one CLI-like path is a redundant package private peer surface."""
    if path.name == '__main__.py':
        return False
    if path.name == '__init__.py':
        return path.with_name('__main__.py').is_file()
    if not path.with_name('__main__.py').is_file():
        return False
    return path.name == 'main.py' or path.stem.startswith('_')


# ============================================================================
# Private Helpers
# ============================================================================


def _package_src_root(root: Path, path: Path) -> Optional[Path]:
    try:
        rel = path.resolve().relative_to(root.resolve())
    except (OSError, ValueError):
        return None
    parts = rel.parts
    if len(parts) < _PACKAGE_SRC_ROOT_PART_COUNT:
        return None
    if parts[0] != 'packages' or parts[2] != 'src':
        return None
    return root / parts[0] / parts[1] / parts[2]


def _has_main_entrypoint(text: str) -> bool:
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    return any(_is_main_guard(node) for node in tree.body if isinstance(node, ast.If))


def _has_completion_cli_app(text: str) -> bool:
    if _CLI_APP_RE.search(text) is not None:
        return True
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return False
    return any(_is_module_level_name_binding(node, name='app') for node in tree.body)


def _is_main_guard(node: ast.If) -> bool:
    test = node.test
    if not isinstance(test, ast.Compare):
        return False
    if len(test.ops) != 1 or len(test.comparators) != 1:
        return False
    if not isinstance(test.ops[0], ast.Eq):
        return False
    left = test.left
    right = test.comparators[0]
    if not isinstance(left, ast.Name) or left.id != '__name__':
        return False
    return is_literal_value(right, '__main__')


def _is_module_level_name_binding(node: ast.stmt, *, name: str) -> bool:
    if isinstance(node, ast.Assign):
        return any(isinstance(target, ast.Name) and target.id == name for target in node.targets)
    return (
        isinstance(node, ast.AnnAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == name
    )


def _iter_cli_command_sources_uncached(_root: Path, candidates: Iterable[Path]) -> Iterable[Path]:
    for path in candidates:
        if is_cli_command_source(path):
            yield path


def _iter_cli_command_sources_cached(root: Path, candidates: Iterable[Path]) -> Iterable[Path]:
    cache_path = _resolve_cli_command_cache_path(root)
    cache_entries = _load_cli_command_cache(cache_path)
    cache_keys = set()
    cache_dirty = False
    for path in candidates:
        rel = path.relative_to(root)
        rel_key = rel.as_posix()
        cache_keys.add(rel_key)
        token = path_stat_token(path)
        if token is None:
            if rel_key in cache_entries:
                cache_entries.pop(rel_key, None)
                cache_dirty = True
            continue
        cached = cache_entries.get(rel_key)
        if cached and cached.get('token') == token:
            is_cli = bool(cached.get('is_cli'))
        else:
            is_cli = is_cli_command_source(path)
            cache_entries[rel_key] = {'token': token, 'is_cli': is_cli}
            cache_dirty = True
        if is_cli:
            yield path
    if _prune_cli_command_cache(cache_entries, cache_keys):
        cache_dirty = True
    if cache_dirty:
        _save_cli_command_cache(cache_path, cache_entries)
