"""Tests for policy preflight import boundaries."""

# ============================================================================
# Imports
# ============================================================================

import ast
from collections.abc import Iterable
from pathlib import Path

# ============================================================================
# Test Data
# ============================================================================

_PREFLIGHT_ROOT = Path(
    'packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight'
)
_FORBIDDEN_PREFIX = 'di_effect_tooling.repo.policy.checks.cli'

# ============================================================================
# Private Helpers
# ============================================================================


def _imported_modules(path: Path) -> Iterable[str]:
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                yield str(alias.name or '').strip()
            continue
        if isinstance(node, ast.ImportFrom) and node.module:
            yield str(node.module or '').strip()


# ============================================================================
# Tests
# ============================================================================


def test_policy_runtime_preflight_does_not_import_cli_check_surfaces() -> None:
    violations = []
    for path in sorted(_PREFLIGHT_ROOT.rglob('*.py')):
        violations.extend(
            f'{path}:{imported}'
            for imported in _imported_modules(path)
            if imported == _FORBIDDEN_PREFIX or imported.startswith(_FORBIDDEN_PREFIX + '.')
        )

    assert violations == []
