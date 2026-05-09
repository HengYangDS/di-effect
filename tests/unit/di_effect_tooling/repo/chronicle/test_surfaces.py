"""Surface governance tests for `di_effect_tooling.repo.chronicle`."""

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
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/__init__.py'),
)
_IMPLEMENTATION_MODULES: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/envelopes.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/loading.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/normalization.py'),
    Path('packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/resolution.py'),
)
_DELETED_SHARED_MODULE = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/chronicle/shared.py'
)
_RESIDUAL_SCAN_ROOTS: Tuple[Path, ...] = (
    Path('packages/di-effect-tooling/src'),
    Path('packages/di-effect-cli/src'),
    Path('tests'),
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


def test_chronicle_package_boundaries_remain_docstring_only() -> None:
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


def test_chronicle_shared_shell_stays_deleted_and_unreferenced() -> None:
    root = _repo_root()
    violations: List[str] = []
    self_path = Path(__file__).resolve().relative_to(root)

    assert not (root / _DELETED_SHARED_MODULE).exists()

    for rel_path in _IMPLEMENTATION_MODULES:
        assert (root / rel_path).is_file()

    for scan_root in _RESIDUAL_SCAN_ROOTS:
        for path in (root / scan_root).rglob('*.py'):
            rel_path = path.relative_to(root)
            if rel_path == self_path:
                continue
            for line_no, line in enumerate(path.read_text(encoding='utf-8').splitlines(), start=1):
                if 'di_effect_tooling.repo.chronicle.shared' in line:
                    violations.append(f'{rel_path.as_posix()}:{line_no}: {line.strip()}')
                if 'repo/chronicle/shared.py' in line:
                    violations.append(f'{rel_path.as_posix()}:{line_no}: {line.strip()}')

    assert violations == []
