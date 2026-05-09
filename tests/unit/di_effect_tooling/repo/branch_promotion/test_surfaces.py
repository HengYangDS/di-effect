"""Surface governance tests for `di_effect_tooling.repo.branch_promotion`."""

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
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/__init__.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/__init__.py'),
)
_IMPLEMENTATION_MODULES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/policy.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/evaluator.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/remote_audit.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/fast_forward.py'),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/'
        'audit_forbidden_remote_branches.py'
    ),
    Path(
        'packages/di-effect-tooling/src/di_effect_tooling/repo/branch_promotion/cli/'
        'fast_forward_master.py'
    ),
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


def test_branch_promotion_package_boundaries_remain_docstring_only() -> None:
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


def test_branch_promotion_modules_do_not_declare_export_noise() -> None:
    root = _repo_root()
    violations: List[str] = []

    for rel_path in _IMPLEMENTATION_MODULES:
        for line_no, line in enumerate(
            (root / rel_path).read_text(encoding='utf-8').splitlines(), start=1
        ):
            stripped = line.strip()
            if stripped == '# Exports' or '__all__ =' in line:
                violations.append(f'{rel_path.as_posix()}:{line_no}: {stripped}')

    assert violations == []
