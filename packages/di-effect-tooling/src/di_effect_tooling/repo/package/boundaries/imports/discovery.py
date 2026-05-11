"""Package import-contract discovery helpers.

Responsibility: extract internal package imports from package source trees.
Usage: import from import-contract evaluation and focused runtime tests.
Boundary: source scanning and AST extraction only; no metadata contract comparison.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
import re
from pathlib import Path
from typing import Optional
from typing import Pattern
from typing import Set

from di_effect_stdlib.io.path_scan import iter_repo_paths_by_suffix
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.python_ast.inspection import iter_import_targets

# ============================================================================
# Types and Constants
# ============================================================================

OPTIONAL_INTERNAL_DEP_PATTERN = re.compile(
    r"""(?:optional|require_optional|ecosystem_optional_dependency_descriptor)\(\s*['\"](di-effect-[^'\"]+)['\"]"""
)
_OPTIONAL_INTERNAL_DEP_CALL_NAMES = frozenset(
    (
        'ecosystem_optional_dependency_descriptor',
        'optional',
        'require_optional',
    )
)
_INTERNAL_IMPORT_TEXT_HINTS = (
    'di_effect_',
    'di-effect-',
    'ecosystem_optional_dependency_descriptor(',
    'optional(',
    'require_optional(',
)

# ============================================================================
# Public API
# ============================================================================


def collect_internal_package_imports(src_dir: Path) -> Set[str]:
    """Return internal package imports under one package source tree."""
    imported: Set[str] = set()
    for path in iter_repo_paths_by_suffix(src_dir, suffixes=['.py']):
        try:
            text = read_text(path, encoding='utf-8', errors='ignore')
        except OSError:
            continue
        if not _may_need_internal_import_scan(text):
            continue
        imported.update(collect_imports_from_text(text))
    return imported


def collect_imports_from_text(
    text: str,
    *,
    pattern: Pattern[str] = OPTIONAL_INTERNAL_DEP_PATTERN,
) -> Set[str]:
    """Return internal package names imported by one source payload."""
    imported = {match.lower() for match in pattern.findall(text)}
    if not _may_need_ast_import_scan(text):
        return imported
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return imported
    imported.update(_collect_optional_internal_dependency_calls(tree))
    for target in iter_import_targets(tree):
        package = _package_name_for_module(target.module)
        if package:
            imported.add(package)
    return imported


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_optional_internal_dependency_calls(tree: ast.AST) -> Set[str]:
    imported: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if _call_name(node.func) not in _OPTIONAL_INTERNAL_DEP_CALL_NAMES:
            continue
        if not node.args:
            continue
        package = _string_literal_value(node.args[0])
        if package and package.startswith('di-effect-'):
            imported.add(package.lower())
    return imported


def _package_name_for_module(module: str) -> Optional[str]:
    if not module.startswith('di_effect_'):
        return None
    root = module.split('.', 1)[0]
    suffix = root[len('di_effect_') :]
    if not suffix:
        return None
    return 'di-effect-' + suffix.replace('_', '-')


def _call_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _string_literal_value(node: ast.AST) -> Optional[str]:
    value = getattr(node, 'value', None)
    if isinstance(value, str):
        return value
    legacy_value = getattr(node, 's', None)
    if isinstance(legacy_value, str):
        return legacy_value
    return None


def _may_need_internal_import_scan(text: str) -> bool:
    return any(hint in text for hint in _INTERNAL_IMPORT_TEXT_HINTS)


def _may_need_ast_import_scan(text: str) -> bool:
    return (
        'import ' in text
        or 'from ' in text
        or any(name in text for name in _OPTIONAL_INTERNAL_DEP_CALL_NAMES)
    )
