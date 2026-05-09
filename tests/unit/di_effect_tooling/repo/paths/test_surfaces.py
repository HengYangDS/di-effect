"""Surface governance tests for `di_effect_tooling.repo.paths`."""

# ============================================================================
# Imports
# ============================================================================

import ast
from pathlib import Path
from typing import List
from typing import Tuple

# ============================================================================
# Test Data
# ============================================================================

_PACKAGE_BOUNDARIES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/__init__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/__init__.py'),
)
_IMPLEMENTATION_MODULES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/docs_scope.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/output.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/packages.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/publication.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/resolution.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/artifacts.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/cache.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/directories.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/tools.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/var.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/state/venv.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/paths/strings.py'),
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root."""
    return Path(__file__).resolve().parents[5]


# ============================================================================
# Tests
# ============================================================================


def test_paths_package_boundaries_remain_docstring_only() -> None:
    root = _repo_root()

    for rel_path in _PACKAGE_BOUNDARIES:
        tree = ast.parse(
            (root / rel_path).read_text(encoding='utf-8'), filename=rel_path.as_posix()
        )
        body = list(getattr(tree, 'body', ()))

        assert len(body) == 1
        assert isinstance(body[0], ast.Expr)
        assert isinstance(body[0].value, ast.Constant)
        assert isinstance(body[0].value.value, str)


def test_paths_modules_do_not_reference_deleted_state_kernel_surface() -> None:
    root = _repo_root()
    violations: List[str] = []

    for rel_path in _IMPLEMENTATION_MODULES:
        if 'di_effect_tooling.repo.paths.state.kernel' in (root / rel_path).read_text(
            encoding='utf-8'
        ):
            violations.append(rel_path.as_posix())

    assert violations == []
