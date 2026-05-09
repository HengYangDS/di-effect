"""Regression coverage for declaration-only package boundaries."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import Iterable
from typing import List

from di_effect_tooling.repo.layout.package_boundary import (
    package_boundary_docstring_is_verbose_template,
)
from di_effect_tooling.repo.package.boundaries.init.policy import (
    load_package_init_boundaries_policy,
)
from di_effect_tooling.repo.paths.packages import package_src_paths

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the current repository root."""
    return Path(__file__).resolve().parents[4]


def _governed_package_init_roots(root: Path) -> Iterable[Path]:
    """Yield governed package-init scan roots from package paths and boundary policy."""
    for src_root in package_src_paths(root):
        yield Path(src_root).resolve()

    policy = load_package_init_boundaries_policy(root)
    for rel_root in policy.scan_roots:
        base = (root / rel_root).resolve()
        if base.is_dir():
            yield base


def _iter_active_package_init_paths(root: Path) -> Iterable[Path]:
    """Yield governed implementation-surface ``__init__`` files under governed roots."""
    for base in _governed_package_init_roots(root):
        yield from sorted(base.rglob('__init__.py'))


def _declaration_issue(path: Path) -> str:
    """Return a declaration-only issue for one package init, or an empty string."""
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    body = list(tree.body)
    if not body or not _is_docstring_expr(body[0]):
        return 'missing declaration docstring'
    if len(body) > 1:
        return 'runtime body present'
    value = str(getattr(getattr(body[0], 'value', None), 'value', '') or '')
    if package_boundary_docstring_is_verbose_template(value):
        return 'verbose package-boundary template'
    return ''


def _is_docstring_expr(node: ast.AST) -> bool:
    """Return whether one node is the module docstring expression."""
    return (
        isinstance(node, ast.Expr)
        and isinstance(getattr(node, 'value', None), ast.Constant)
        and isinstance(node.value.value, str)
    )


# ============================================================================
# Tests
# ============================================================================


def test_active_package_boundaries_stay_declaration_only() -> None:
    root = _repo_root()
    issues: List[str] = []

    for path in _iter_active_package_init_paths(root):
        issue = _declaration_issue(path)
        if issue:
            rel_path = path.relative_to(root).as_posix()
            issues.append(f'{rel_path}: {issue}')

    assert issues == []
