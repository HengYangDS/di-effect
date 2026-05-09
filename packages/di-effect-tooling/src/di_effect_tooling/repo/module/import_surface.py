"""Repository import surface analysis helpers.

Responsibility: Resolve repository Python modules and exported symbols from tracked package sources.
Usage: Import from policy checks that validate canonical module or symbol import paths.
Boundary: Pure filesystem and AST analysis only; no policy decisions or CLI behavior.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.paths.packages import package_src_paths

# ============================================================================
# Types and Constants
# ============================================================================

_SOURCE_ROOTS_CACHE: Dict[str, Tuple[Path, ...]] = {}
_RESOLVED_PATH_CACHE: Dict[str, Path] = {}
_RESOLVED_SOURCE_ROOTS_CACHE: Dict[str, Tuple[Path, ...]] = {}
_MODULE_FILE_CACHE: Dict[Tuple[str, str], Optional[Path]] = {}
_MODULE_NAME_CACHE: Dict[Tuple[str, str], Optional[str]] = {}
_MODULE_EXPORT_CACHE: Dict[str, Tuple[str, ...]] = {}

# ============================================================================
# Public API
# ============================================================================


def source_roots(root: Path) -> Tuple[Path, ...]:
    """Return package source roots for the repository."""
    key = _root_cache_key(root)
    cached = _SOURCE_ROOTS_CACHE.get(key)
    if cached is not None:
        return cached
    roots = tuple(package_src_paths(root))
    _SOURCE_ROOTS_CACHE[key] = roots
    return roots


def resolve_module_file(root: Path, module: str) -> Optional[Path]:
    """Resolve one import module to a repository file."""
    cache_key = (_root_cache_key(root), module)
    if cache_key in _MODULE_FILE_CACHE:
        return _MODULE_FILE_CACHE[cache_key]
    rel_path = Path(*module.split('.'))
    for src_root in source_roots(root):
        package_init = src_root / rel_path / '__init__.py'
        if package_init.is_file():
            _MODULE_FILE_CACHE[cache_key] = package_init
            return package_init
        module_file = (src_root / rel_path).with_suffix('.py')
        if module_file.is_file():
            _MODULE_FILE_CACHE[cache_key] = module_file
            return module_file
    _MODULE_FILE_CACHE[cache_key] = None
    return None


def resolve_module_dir(root: Path, module: str) -> Optional[Path]:
    """Return the directory for one repository package or subpackage module."""
    if not module.startswith('di_effect_'):
        return None
    parts = [part for part in module.split('.') if part]
    if not parts:
        return None
    for src_root in source_roots(root):
        package_dir = src_root.joinpath(*parts)
        if package_dir.is_dir():
            return package_dir
    return None


def resolve_non_package_parent_module_file(root: Path, module: str) -> Optional[Path]:
    """Return the nearest repository ``.py`` parent that cannot own submodules."""
    parts = [part for part in module.split('.') if part]
    for end in range(1, len(parts)):
        parent = '.'.join(parts[:end])
        parent_file = resolve_module_file(root, parent)
        if parent_file is not None and parent_file.name != '__init__.py':
            return parent_file
    return None


def resolve_package_root_dir(root: Path, module: str) -> Optional[Path]:
    """Return the directory for one top-level repository package module."""
    if '.' in module or not module.startswith('di_effect_'):
        return None
    return resolve_module_dir(root, module)


def module_name_for_path(root: Path, path: Path) -> Optional[str]:
    """Return the importable module name for one repository Python path."""
    root_key = _root_cache_key(root)
    cache_key = (root_key, path.as_posix())
    cached = _MODULE_NAME_CACHE.get(cache_key)
    if cached is not None or cache_key in _MODULE_NAME_CACHE:
        return cached
    resolved_path = _resolve_path(path)
    for src_root in _resolved_source_roots(root):
        try:
            rel = resolved_path.relative_to(src_root)
        except ValueError:
            continue
        if rel.name == '__init__.py':
            parts = rel.parent.parts
        elif rel.suffix == '.py':
            parts = rel.with_suffix('').parts
        else:
            _MODULE_NAME_CACHE[cache_key] = None
            return None
        if not parts:
            _MODULE_NAME_CACHE[cache_key] = None
            return None
        result = '.'.join(parts)
        _MODULE_NAME_CACHE[cache_key] = result
        return result
    _MODULE_NAME_CACHE[cache_key] = None
    return None


def package_name_for_module(module: str) -> Optional[str]:
    """Return the repository package name owning one import module."""
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def symbol_exists(module_file: Path, symbol: str) -> bool:
    """Return whether one imported symbol exists in the owning module or package."""
    if module_file.name == '__init__.py' and _child_module_exists(module_file.parent, symbol):
        return True
    return symbol in _module_exports(module_file)


# ============================================================================
# Private Helpers
# ============================================================================


def _child_module_exists(package_dir: Path, symbol: str) -> bool:
    return (package_dir / f'{symbol}.py').is_file() or (
        package_dir / symbol / '__init__.py'
    ).is_file()


def _module_exports(module_file: Path) -> Tuple[str, ...]:
    key = _resolve_path(module_file).as_posix()
    cached = _MODULE_EXPORT_CACHE.get(key)
    if cached is not None:
        return cached
    source = read_text(module_file, encoding='utf-8')
    try:
        tree = ast.parse(source, filename=str(module_file))
    except SyntaxError:
        _MODULE_EXPORT_CACHE[key] = ()
        return ()
    exports = set()
    for node in tree.body:
        exports.update(_bound_names(node))
    result = tuple(sorted(exports))
    _MODULE_EXPORT_CACHE[key] = result
    return result


def _bound_names(node: ast.AST) -> Tuple[str, ...]:
    names: Tuple[str, ...] = ()
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        names = (node.name,)
    elif isinstance(node, ast.Import):
        names = tuple(alias.asname or alias.name.split('.', 1)[0] for alias in node.names)
    elif isinstance(node, ast.ImportFrom):
        names = tuple(alias.asname or alias.name for alias in node.names)
    elif isinstance(node, ast.Assign):
        names = _assigned_names(node.targets)
    elif isinstance(node, ast.AnnAssign):
        names = _assigned_name(node.target)
    elif isinstance(node, ast.If):
        names = _collect_nested_bound_names(node.body, node.orelse)
    elif isinstance(node, ast.Try):
        handler_bodies = tuple(handler.body for handler in node.handlers)
        names = _collect_nested_bound_names(
            node.body,
            node.orelse,
            node.finalbody,
            *handler_bodies,
        )
    elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
        names = _collect_nested_bound_names(node.body, node.orelse)
    elif isinstance(node, (ast.With, ast.AsyncWith)):
        names = _collect_nested_bound_names(node.body)
    return names


def _root_cache_key(root: Path) -> str:
    return _resolve_path(root).as_posix()


def _resolve_path(path: Path) -> Path:
    key = path.as_posix()
    cached = _RESOLVED_PATH_CACHE.get(key)
    if cached is not None:
        return cached
    resolved = path.resolve()
    _RESOLVED_PATH_CACHE[key] = resolved
    return resolved


def _resolved_source_roots(root: Path) -> Tuple[Path, ...]:
    key = _root_cache_key(root)
    cached = _RESOLVED_SOURCE_ROOTS_CACHE.get(key)
    if cached is not None:
        return cached
    roots = tuple(_resolve_path(src_root) for src_root in source_roots(root))
    _RESOLVED_SOURCE_ROOTS_CACHE[key] = roots
    return roots


def _collect_nested_bound_names(*blocks: Iterable[ast.stmt]) -> Tuple[str, ...]:
    names = set()
    for block in blocks:
        for child in block:
            names.update(_bound_names(child))
    return tuple(sorted(names))


def _assigned_names(targets: Iterable[ast.expr]) -> Tuple[str, ...]:
    names = []
    for target in targets:
        names.extend(_assigned_name(target))
    return tuple(names)


def _assigned_name(target: ast.expr) -> Tuple[str, ...]:
    if isinstance(target, ast.Name):
        return (target.id,)
    if isinstance(target, (ast.Tuple, ast.List)):
        names = []
        for element in target.elts:
            names.extend(_assigned_name(element))
        return tuple(names)
    return ()
