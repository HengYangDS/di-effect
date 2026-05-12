"""Surface governance tests for `di_effect_tooling.repo.runtime.paths`."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Tuple

from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_PACKAGE_BOUNDARIES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/paths/__init__.py'),
)
_IMPLEMENTATION_MODULES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/paths/root.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/paths/globs.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/paths/pythonpath.py'),
)

# ============================================================================
# Tests
# ============================================================================


def test_runtime_paths_package_boundary_remains_docstring_only() -> None:
    root = repository_root()

    for rel_path in _PACKAGE_BOUNDARIES:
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


def test_runtime_paths_modules_do_not_declare_export_noise() -> None:
    root = repository_root()
    violations: List[str] = []

    for rel_path in _IMPLEMENTATION_MODULES:
        for line_no, line in enumerate(
            (root / rel_path).read_text(encoding='utf-8').splitlines(), start=1
        ):
            stripped = line.strip()
            if stripped == '# Exports' or '__all__ =' in line:
                violations.append(f'{rel_path.as_posix()}:{line_no}: {stripped}')

    assert violations == []
