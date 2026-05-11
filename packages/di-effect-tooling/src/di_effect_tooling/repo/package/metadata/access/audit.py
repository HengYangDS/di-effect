"""Package metadata access audit.

Responsibility: collect restricted package-metadata access issues across tracked Python surfaces.
Usage: import from package-owned CLI surfaces and focused repository policy tests.
Boundary: package-metadata access policy plus AST issue collection only.
"""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import AbstractSet
from typing import Iterable
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_SURFACES_ROOT = (
    Path('packages') / 'di-effect-tooling' / 'src' / 'di_effect_tooling' / 'repo' / 'commands'
)
_RESTRICTED_PACKAGE_METADATA_IMPORTS = {
    'di_effect_tooling.packaging.pyproject_io': {
        'load_pyproject',
    },
    'di_effect_tooling.repo.package.inventory.loading': {
        'collect_package_records',
        'collect_package_records_strict',
    },
    'di_effect_tooling.repo.package.inventory.selection': {
        'resolve_package_records',
    },
}
_RESTRICTED_PACKAGE_METADATA_CALLS = {
    'load_pyproject': 'direct pyproject load via load_pyproject',
    'collect_package_records': 'tolerant package inventory access via collect_package_records',
    'collect_package_records_strict': (
        'direct strict package inventory access via collect_package_records_strict'
    ),
    'resolve_package_records': 'direct package record resolution via resolve_package_records',
}

# ============================================================================
# Public API
# ============================================================================


def iter_command_surface_paths(root: Path) -> Iterable[Path]:
    """Yield package-owned command-surface Python paths."""
    command_root = root / _COMMAND_SURFACES_ROOT
    if not command_root.is_dir():
        return ()
    return sorted(command_root.rglob('*.py'))


def collect_package_metadata_access_issues(root: Path) -> List[str]:
    """Return direct restricted package-metadata access issues from tracked Python surfaces."""
    issues: List[str] = []
    for path in iter_command_surface_paths(root):
        issues.extend(_collect_command_surface_issues(path, root=root))
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _collect_command_surface_issues(path: Path, *, root: Path) -> List[str]:
    rel_path = path.relative_to(root).as_posix()
    try:
        tree = ast.parse(read_text(path, encoding='utf-8'), filename=rel_path)
    except (OSError, SyntaxError) as exc:
        return [f'{rel_path}: parse error: {exc}']
    imported_names = _restricted_imported_names(
        tree,
        restricted_imports=_RESTRICTED_PACKAGE_METADATA_IMPORTS,
    )
    issues = list(
        _iter_restricted_import_issues(
            tree,
            rel_path,
            restricted_imports=_RESTRICTED_PACKAGE_METADATA_IMPORTS,
        )
    )
    issues.extend(_iter_restricted_call_issues(tree, rel_path, imported_names))
    return issues


def _restricted_imported_names(
    tree: ast.AST,
    *,
    restricted_imports: Mapping[str, AbstractSet[str]],
) -> Set[str]:
    imported_names: Set[str] = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if not module_name:
            continue
        restricted_names = restricted_imports.get(module_name)
        if restricted_names is None:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name == '*':
                imported_names.update(restricted_names)
                continue
            if imported_name not in restricted_names:
                continue
            local_name = str(alias.asname or alias.name or '').strip()
            if local_name:
                imported_names.add(local_name)
    return imported_names


def _iter_restricted_import_issues(
    tree: ast.AST,
    rel_path: str,
    *,
    restricted_imports: Mapping[str, AbstractSet[str]],
) -> Iterable[str]:
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom):
            continue
        module_name = str(node.module or '').strip()
        if not module_name:
            continue
        restricted_names = restricted_imports.get(module_name)
        if restricted_names is None:
            continue
        for alias in node.names:
            imported_name = str(alias.name or '').strip()
            if imported_name == '*':
                yield (
                    f'{rel_path}:{node.lineno}: wildcard import from {module_name} hides restricted package metadata APIs'
                )
                continue
            if imported_name not in restricted_names:
                continue
            yield (
                f'{rel_path}:{node.lineno}: direct restricted package metadata import from {module_name}: {imported_name}'
            )


def _iter_restricted_call_issues(
    tree: ast.AST,
    rel_path: str,
    imported_names: Set[str],
) -> Iterable[str]:
    for node in ast.walk(tree):
        issue = _call_issue(node, rel_path, imported_names=imported_names)
        if issue is not None:
            yield issue


def _call_issue(
    node: ast.AST,
    rel_path: str,
    *,
    imported_names: Set[str],
) -> Optional[str]:
    if not isinstance(node, ast.Call):
        return None
    call_name = _call_name(node)
    if not call_name or call_name in imported_names:
        return None
    detail = _RESTRICTED_PACKAGE_METADATA_CALLS.get(call_name)
    if detail is None:
        return None
    return f'{rel_path}:{node.lineno}: {detail}'


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Name):
        return str(func.id or '').strip()
    if isinstance(func, ast.Attribute):
        return str(func.attr or '').strip()
    return ''
