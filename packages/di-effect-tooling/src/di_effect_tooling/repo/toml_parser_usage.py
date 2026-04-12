"""Shared direct-TOML-parser usage scanning helpers.

Responsibility: detect direct ``tomllib`` imports/calls in targeted Python modules.
Usage: import from focused policy checks that enforce canonical TOML helper boundaries.
Boundary: filesystem reads plus AST analysis only; no mutation or policy orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Set

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Exports
# ============================================================================

__all__ = ['collect_direct_toml_parser_usage_issues']

_TOML_LOAD_ATTRS = {'load', 'loads'}


def collect_direct_toml_parser_usage_issues(
    root: Path,
    *,
    target_paths: Iterable[Path],
    allowed_paths: Iterable[Path] = (),
) -> List[str]:
    """Collect direct ``tomllib`` import/call issues from targeted Python files."""
    issues: List[str] = []
    allowed_rel_paths = _normalize_allowed_paths(root, allowed_paths)
    for path in sorted(target_paths, key=lambda item: item.as_posix()):
        rel_path = path.relative_to(root)
        if rel_path in allowed_rel_paths:
            continue
        rel_path_text = rel_path.as_posix()
        try:
            tree = ast.parse(read_text(path, encoding='utf-8'), filename=rel_path_text)
        except (OSError, SyntaxError) as exc:
            issues.append(f'{rel_path_text}: parse error: {exc}')
            continue
        binds_tomllib_name = _binds_tomllib_name(tree)
        issues.extend(_iter_disallowed_import_issues(tree, rel_path_text))
        for node in ast.walk(tree):
            if not _is_direct_tomllib_call(node):
                continue
            if binds_tomllib_name:
                continue
            issues.append(
                '{0}:{1}: direct TOML parser call via tomllib.{2}'.format(
                    rel_path_text,
                    node.lineno,
                    node.func.attr,
                )
            )
    return issues


def _normalize_allowed_paths(root: Path, allowed_paths: Iterable[Path]) -> Set[Path]:
    """Return allowed paths normalized relative to ``root`` when possible."""
    normalized_paths: Set[Path] = set()
    for path in allowed_paths:
        try:
            normalized_path = path.relative_to(root) if path.is_absolute() else path
        except ValueError:
            normalized_path = path
        normalized_paths.add(normalized_path)
    return normalized_paths


def _iter_disallowed_import_issues(tree: ast.AST, rel_path: str) -> Iterable[str]:
    """Yield direct TOML-parser import issues for one Python module."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                if module_name == 'tomllib':
                    yield f'{rel_path}:{node.lineno}: direct TOML parser import via tomllib'
                    continue
                if module_name == 'di_effect_compat.toml':
                    yield ('{0}:{1}: direct TOML parser import via di_effect_compat.toml').format(
                        rel_path, node.lineno
                    )
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name not in {'tomllib', 'di_effect_compat.toml'}:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name == '*':
                yield ('{0}:{1}: wildcard import from {2} hides direct TOML parser usage').format(
                    rel_path, node.lineno, module_name
                )
                continue
            yield ('{0}:{1}: direct TOML parser import from {2}: {3}').format(
                rel_path, node.lineno, module_name, imported_name
            )


def _binds_tomllib_name(tree: ast.AST) -> bool:
    """Return whether the module binds the canonical ``tomllib`` local name."""
    return any(local_name == 'tomllib' for local_name in _iter_tomllib_local_bindings(tree))


def _iter_tomllib_local_bindings(tree: ast.AST) -> Iterable[str]:
    """Yield local names bound to TOML parser imports."""
    for node in ast.walk(tree):
        yield from _iter_stdlib_tomllib_local_bindings(node)
        yield from _iter_compat_tomllib_local_bindings(node)


def _iter_stdlib_tomllib_local_bindings(node: ast.AST) -> Iterable[str]:
    """Yield local names bound from ``import tomllib`` statements."""
    if not isinstance(node, ast.Import):
        return ()
    return tuple(
        local_name
        for alias in node.names
        if str(alias.name or '').strip() == 'tomllib'
        for local_name in [str(alias.asname or alias.name or '').strip()]
        if local_name
    )


def _iter_compat_tomllib_local_bindings(node: ast.AST) -> Iterable[str]:
    """Yield local names bound from ``from di_effect_compat.toml import tomllib``."""
    if not isinstance(node, ast.ImportFrom):
        return ()
    if str(node.module or '').strip() != 'di_effect_compat.toml':
        return ()
    return tuple(
        local_name
        for alias in node.names
        if str(alias.name or '').strip() == 'tomllib'
        for local_name in [str(alias.asname or alias.name or '').strip()]
        if local_name
    )


def _is_direct_tomllib_call(node: ast.AST) -> bool:
    """Return whether the node is a direct ``tomllib.load[s]`` call."""
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if not isinstance(func, ast.Attribute):
        return False
    if func.attr not in _TOML_LOAD_ATTRS:
        return False
    value = func.value
    return isinstance(value, ast.Name) and value.id == 'tomllib'
