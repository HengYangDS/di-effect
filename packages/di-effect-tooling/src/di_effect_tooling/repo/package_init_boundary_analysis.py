"""Package ``__init__`` boundary analysis helpers.

Responsibility: Analyze package ``__init__`` files against tracked boundary policy.
Usage: Import from repo checks that need to classify declaration-only package boundaries.
Boundary: Pure AST analysis only; no git, repository walking, or runtime execution.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS,
)
from di_effect_tooling.repo.package_init_boundaries_policy import (
    PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'MODULE_GETATTR_MESSAGE',
    'NONEMPTY_ALL_MESSAGE',
    'PUBLIC_DEFINITION_MESSAGE',
    'SAME_PACKAGE_IMPORT_MESSAGE',
    'boundary_only_package_init_path',
    'boundary_only_package_init_text',
    'is_package_init_boundary_exempt',
    'scan_package_init_path',
    'scan_package_init_text',
]

# ============================================================================
# Types and Constants
# ============================================================================

SAME_PACKAGE_IMPORT_MESSAGE = (
    'package __init__ must not import modules from the same package root; '
    'import concrete modules at call sites instead'
)
PUBLIC_DEFINITION_MESSAGE = (
    'package __init__ must not define public functions or classes; '
    'keep package boundaries declaration-only'
)
MODULE_GETATTR_MESSAGE = (
    'package __init__ must not define module-level __getattr__; '
    'use concrete submodule imports instead'
)
NONEMPTY_ALL_MESSAGE = (
    'package __init__ must not define non-empty __all__; '
    'package boundaries must not expose symbols through __all__'
)

# ============================================================================
# Public API
# ============================================================================


def is_package_init_boundary_exempt(rel_path: str) -> bool:
    """Return whether one repo-relative init path is exempt from boundary-only rules.

    Args:
        rel_path (str): Input rel path.

    Returns:
        bool: Computed result.
    """
    candidate = Path(rel_path)
    return any(
        candidate.match(pattern) or rel_path == pattern
        for pattern in PACKAGE_INIT_BOUNDARIES_EXEMPT_PATHS
    )


def scan_package_init_text(
    text: str,
    *,
    package_root_name: str,
    filename: str = '<string>',
) -> List[Tuple[int, str]]:
    """Return package-init boundary issues for one source string.

    Args:
        text (str): Input text.
        package_root_name (str): Input package root name.
        filename (str): Input filename.

    Returns:
        List[Tuple[int, str]]: Computed result.
    """
    tree = ast.parse(text, filename=filename)
    issues = _same_package_import_issues(tree, package_root_name=package_root_name)
    issues.extend(_public_definition_issues(tree))
    issues.extend(_module_getattr_issues(tree))
    issues.extend(_nonempty_all_issues(tree))
    return sorted(set(issues))


def scan_package_init_path(path: Path, *, package_root_name: str) -> List[Tuple[int, str]]:
    """Return package-init boundary issues for one file path.

    Args:
        path (Path): Filesystem path.
        package_root_name (str): Input package root name.

    Returns:
        List[Tuple[int, str]]: Computed result.
    """
    return scan_package_init_text(
        _read_python_text(path),
        package_root_name=package_root_name,
        filename=str(path),
    )


def boundary_only_package_init_text(
    text: str,
    *,
    package_root_name: str,
    filename: str = '<string>',
) -> bool:
    """Return whether one package init stays declaration-only under current policy.

    Args:
        text (str): Input text.
        package_root_name (str): Input package root name.
        filename (str): Input filename.

    Returns:
        bool: Computed result.
    """
    try:
        issues = scan_package_init_text(
            text,
            package_root_name=package_root_name,
            filename=filename,
        )
    except SyntaxError:
        return False
    return not issues


def boundary_only_package_init_path(path: Path, *, package_root_name: str) -> bool:
    """Return whether one package init file stays declaration-only under current policy.

    Args:
        path (Path): Filesystem path.
        package_root_name (str): Input package root name.

    Returns:
        bool: Computed result.
    """
    return boundary_only_package_init_text(
        _read_python_text(path),
        package_root_name=package_root_name,
        filename=str(path),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _read_python_text(path: Path) -> str:
    """Read one Python file with a permissive UTF-8 fallback.

    Args:
        path (Path): Filesystem path.

    Returns:
        str: Computed result.
    """
    try:
        return read_text(path, encoding='utf-8')
    except UnicodeDecodeError:
        return read_text(path, encoding='utf-8', errors='ignore')


def _all_assignments(tree: ast.Module) -> Iterable[Tuple[int, ast.AST]]:
    """Yield ``__all__`` assignments at module scope.

    Args:
        tree (ast.Module): Input tree.

    Yields:
        Tuple[int, ast.AST]: Computed result.
    """
    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(
                isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets
            ):
                yield int(getattr(node, 'lineno', 1)), node.value
        elif isinstance(node, ast.AnnAssign):
            target = node.target
            if isinstance(target, ast.Name) and target.id == '__all__' and node.value is not None:
                yield int(getattr(node, 'lineno', 1)), node.value


def _same_package_import_issues(
    tree: ast.Module,
    *,
    package_root_name: str,
) -> List[Tuple[int, str]]:
    """Return same-package import issues for one package init module.

    Args:
        tree (ast.Module): Parsed package init module.
        package_root_name (str): Package root module name.

    Returns:
        List[Tuple[int, str]]: Same-package import issues.
    """
    if not PACKAGE_INIT_BOUNDARIES_FORBID_SAME_PACKAGE_IMPORTS:
        return []
    return [
        (line_no, SAME_PACKAGE_IMPORT_MESSAGE)
        for line_no in _same_package_import_lines(tree, package_root_name)
    ]


def _public_definition_issues(tree: ast.Module) -> List[Tuple[int, str]]:
    """Return public definition issues for one package init module.

    Args:
        tree (ast.Module): Parsed package init module.

    Returns:
        List[Tuple[int, str]]: Public definition issues.
    """
    if not PACKAGE_INIT_BOUNDARIES_FORBID_PUBLIC_DEFINITIONS:
        return []
    issues = []
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        if node.name == '__getattr__' or node.name.startswith('_'):
            continue
        issues.append((int(getattr(node, 'lineno', 1)), PUBLIC_DEFINITION_MESSAGE))
    return issues


def _module_getattr_issues(tree: ast.Module) -> List[Tuple[int, str]]:
    """Return module-level ``__getattr__`` issues for one package init module.

    Args:
        tree (ast.Module): Parsed package init module.

    Returns:
        List[Tuple[int, str]]: Module-level ``__getattr__`` issues.
    """
    if not PACKAGE_INIT_BOUNDARIES_FORBID_MODULE_GETATTR:
        return []
    return [
        (int(getattr(node, 'lineno', 1)), MODULE_GETATTR_MESSAGE)
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == '__getattr__'
    ]


def _nonempty_all_issues(tree: ast.Module) -> List[Tuple[int, str]]:
    """Return non-empty ``__all__`` issues for one package init module.

    Args:
        tree (ast.Module): Parsed package init module.

    Returns:
        List[Tuple[int, str]]: Non-empty ``__all__`` issues.
    """
    if not PACKAGE_INIT_BOUNDARIES_FORBID_NONEMPTY_ALL:
        return []
    return [
        (line_no, NONEMPTY_ALL_MESSAGE)
        for line_no, value_node in _all_assignments(tree)
        if _is_nonempty_all(value_node)
    ]


def _is_nonempty_all(value_node: ast.AST) -> bool:
    """Return whether one ``__all__`` value is non-empty or dynamic.

    Args:
        value_node (ast.AST): Input value node.

    Returns:
        bool: Computed result.
    """
    try:
        value = ast.literal_eval(value_node)
    except Exception:  # noqa: BLE001
        return True
    if isinstance(value, (list, tuple, set, frozenset)):
        return bool(value)
    return bool(value)


def _same_package_import_lines(tree: ast.AST, package_root_name: str) -> List[int]:
    """Return line numbers of same-package imports.

    Args:
        tree (ast.AST): Input tree.
        package_root_name (str): Input package root name.

    Returns:
        List[int]: Computed result.
    """
    lines = []
    prefix = package_root_name + '.'
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            if node.level > 0:
                lines.append(int(getattr(node, 'lineno', 1)))
                continue
            module = str(node.module or '').strip()
            if module == package_root_name or module.startswith(prefix):
                lines.append(int(getattr(node, 'lineno', 1)))
        elif isinstance(node, ast.Import):
            if any(
                alias.name == package_root_name or alias.name.startswith(prefix)
                for alias in node.names
            ):
                lines.append(int(getattr(node, 'lineno', 1)))
    return sorted(set(lines))
