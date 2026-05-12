"""Shared assertions for repository surface-governance tests."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List

# ============================================================================
# Public API
# ============================================================================


def repo_root() -> Path:
    """Return the repository root."""
    for candidate in Path(__file__).resolve().parents:
        if (candidate / 'pyproject.toml').is_file():
            return candidate
    raise AssertionError('repository root not found')


def python_files(source_root: Path) -> List[Path]:
    """Return all Python files under one repo subtree relative to the repo root."""
    root = repo_root()
    return sorted(path.relative_to(root) for path in (root / source_root).rglob('*.py'))


def assert_docstring_only_package_boundaries(source_root: Path) -> None:
    """Assert package boundaries are declaration-only: empty or docstring-only."""
    root = repo_root()

    for rel_path in python_files(source_root):
        if rel_path.name != '__init__.py':
            continue
        tree = ast.parse(
            (root / rel_path).read_text(encoding='utf-8'), filename=rel_path.as_posix()
        )
        body = list(getattr(tree, 'body', ()))

        if not body:
            continue
        assert len(body) == 1
        assert isinstance(body[0], ast.Expr)
        assert isinstance(body[0].value, ast.Constant)
        assert isinstance(body[0].value.value, str)


def assert_modules_do_not_declare_export_noise(source_root: Path) -> None:
    """Assert that implementation modules avoid export declarations and import-only shells."""
    root = repo_root()
    violations: List[str] = []

    for rel_path in python_files(source_root):
        if rel_path.name == '__init__.py':
            continue
        text = (root / rel_path).read_text(encoding='utf-8')
        for line_no, line in enumerate(text.splitlines(), start=1):
            stripped = line.strip()
            if stripped == '# Exports' or stripped.startswith('__all__'):
                violations.append(f'{rel_path.as_posix()}:{line_no}: {stripped}')
        tree = ast.parse(text, filename=rel_path.as_posix())
        body = [node for node in tree.body if not _is_docstring(node)]
        if not body:
            continue
        if all(_is_import_or_export_assignment(node) for node in body):
            violations.append(f'{rel_path.as_posix()}: import-only export shell')

    assert violations == []


def assert_surface_governance(source_root: Path) -> None:
    """Assert the full repository surface-boundary contract for one subtree."""
    assert_docstring_only_package_boundaries(source_root)
    assert_modules_do_not_declare_export_noise(source_root)


# ============================================================================
# Private Helpers
# ============================================================================


def _is_docstring(node: ast.AST) -> bool:
    """Return whether one top-level AST node is a module docstring."""
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def _is_import_or_export_assignment(node: ast.AST) -> bool:
    """Return whether one top-level AST node is import-only or ``__all__``."""
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return True
    if not isinstance(node, ast.Assign):
        return False
    return any(isinstance(target, ast.Name) and target.id == '__all__' for target in node.targets)
