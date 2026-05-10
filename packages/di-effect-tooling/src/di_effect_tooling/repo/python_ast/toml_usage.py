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
from typing import Optional
from typing import Set

from typing_extensions import Protocol
from typing_extensions import TypeGuard

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.python_ast.files import ParsedPythonModule
from di_effect_tooling.repo.python_ast.files import ParsedPythonModuleCache
from di_effect_tooling.repo.python_ast.files import collect_python_ast_issues

# ============================================================================
# Types and Constants
# ============================================================================

_TOML_LOAD_ATTRS = {'load', 'loads'}

# ============================================================================
# Public API
# ============================================================================


def collect_direct_toml_parser_usage_issues(
    root: Path,
    *,
    target_paths: Iterable[Path],
    allowed_paths: Iterable[Path] = (),
    module_cache: Optional[ParsedPythonModuleCache] = None,
    module_filter: Optional['_ParsedPythonFilter'] = None,
    source_filter: Optional['_SourceFilter'] = None,
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> List[str]:
    """Collect direct ``tomllib`` import/call issues from targeted Python files."""
    allowed_rel_paths = _normalize_allowed_paths(root, allowed_paths)

    def _collect_one(module: ParsedPythonModule) -> Iterable[str]:
        if module_filter is not None and not module_filter(module):
            return ()
        return _collect_direct_toml_parser_issues_for_module(module)

    return collect_python_ast_issues(
        root,
        target_paths=_iter_source_filtered_paths(
            (path for path in target_paths if path.relative_to(root) not in allowed_rel_paths),
            module_cache=module_cache,
            source_filter=source_filter,
            source_contains_any=tuple(source_contains_any),
            source_contains_all=tuple(source_contains_all),
        ),
        collector=_collect_one,
        module_cache=module_cache,
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _ParsedPythonFilter(Protocol):
    """Protocol for one parsed-module eligibility predicate."""

    def __call__(self, module: ParsedPythonModule) -> bool: ...


class _SourceFilter(Protocol):
    """Protocol for one source-only eligibility predicate."""

    def __call__(self, source: str) -> bool: ...


def _iter_source_filtered_paths(
    paths: Iterable[Path],
    *,
    module_cache: Optional[ParsedPythonModuleCache],
    source_filter: Optional['_SourceFilter'],
    source_contains_any: Iterable[str] = (),
    source_contains_all: Iterable[str] = (),
) -> Iterable[Path]:
    any_tokens = tuple(source_contains_any)
    all_tokens = tuple(source_contains_all)
    if source_filter is None and not any_tokens and not all_tokens:
        yield from paths
        return
    for path in paths:
        try:
            if module_cache is not None:
                source = module_cache.source(path)
                if all_tokens and not _source_has_all(source, all_tokens):
                    continue
                if any_tokens and not _source_has_any(source, any_tokens):
                    continue
            else:
                source = read_text(
                    path,
                    encoding='utf-8',
                )
                if all_tokens and not _source_has_all(source, all_tokens):
                    continue
                if any_tokens and not _source_has_any(source, any_tokens):
                    continue
        except (OSError, UnicodeError):
            yield path
            continue
        if source_filter is None or source_filter(source or ''):
            yield path


def _source_has_any(source: str, tokens: Iterable[str]) -> bool:
    return any(token in source for token in tokens)


def _source_has_all(source: str, tokens: Iterable[str]) -> bool:
    return all(token in source for token in tokens)


def _collect_direct_toml_parser_issues_for_module(module: ParsedPythonModule) -> Iterable[str]:
    issues = list(_iter_disallowed_import_issues(module.tree, module.rel_path_text))
    binds_tomllib_name = _binds_tomllib_name(module.tree)
    for node in ast.walk(module.tree):
        if not _is_direct_tomllib_call(node):
            continue
        if binds_tomllib_name:
            continue
        func = node.func
        if not isinstance(func, ast.Attribute):
            continue
        issues.append(
            f'{module.rel_path_text}:{node.lineno}: direct TOML parser call via tomllib.{func.attr}'
        )
    return issues


def _normalize_allowed_paths(root: Path, allowed_paths: Iterable[Path]) -> Set[Path]:
    normalized_paths: Set[Path] = set()
    for path in allowed_paths:
        try:
            normalized_path = path.relative_to(root) if path.is_absolute() else path
        except ValueError:
            normalized_path = path
        normalized_paths.add(normalized_path)
    return normalized_paths


def _iter_disallowed_import_issues(tree: ast.AST, rel_path: str) -> Iterable[str]:
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                module_name = str(alias.name or '').strip()
                if module_name == 'tomllib':
                    yield f'{rel_path}:{node.lineno}: direct TOML parser import via tomllib'
                    continue
                if module_name == 'di_effect_compat.packaging.toml':
                    yield (
                        f'{rel_path}:{node.lineno}: direct TOML parser import via di_effect_compat.packaging.toml'
                    )
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if module_name not in {'tomllib', 'di_effect_compat.packaging.toml'}:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name == '*':
                yield (
                    f'{rel_path}:{node.lineno}: wildcard import from {module_name} hides direct TOML parser usage'
                )
                continue
            yield (
                f'{rel_path}:{node.lineno}: direct TOML parser import from {module_name}: {imported_name}'
            )


def _binds_tomllib_name(tree: ast.AST) -> bool:
    return any(local_name == 'tomllib' for local_name in _iter_tomllib_local_bindings(tree))


def _iter_tomllib_local_bindings(tree: ast.AST) -> Iterable[str]:
    for node in ast.walk(tree):
        yield from _iter_stdlib_tomllib_local_bindings(node)
        yield from _iter_compat_tomllib_local_bindings(node)


def _iter_stdlib_tomllib_local_bindings(node: ast.AST) -> Iterable[str]:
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
    if not isinstance(node, ast.ImportFrom):
        return ()
    if str(node.module or '').strip() != 'di_effect_compat.packaging.toml':
        return ()
    return tuple(
        local_name
        for alias in node.names
        if str(alias.name or '').strip() == 'tomllib'
        for local_name in [str(alias.asname or alias.name or '').strip()]
        if local_name
    )


def _is_direct_tomllib_call(node: ast.AST) -> TypeGuard[ast.Call]:
    if not isinstance(node, ast.Call):
        return False
    func = node.func
    if not isinstance(func, ast.Attribute):
        return False
    if func.attr not in _TOML_LOAD_ATTRS:
        return False
    value = func.value
    return isinstance(value, ast.Name) and value.id == 'tomllib'
