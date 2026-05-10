"""Residue guards for repo-runtime process package boundaries."""

# ============================================================================
# Imports
# ============================================================================

import ast
from typing import List

from di_effect_stdlib.io.text import read_text
from tests._factories import repository_root

# ============================================================================
# Test Data
# ============================================================================

_REPO_ROOT = repository_root()
_FORBIDDEN_IMPORT_MODULES = (
    'di_effect_tooling.repo.runtime.process.checked',
    'di_effect_tooling.repo.runtime.process.execution',
    'di_effect_tooling.repo.runtime.process.result',
)
_FORBIDDEN_MODULE_PATHS = (
    _REPO_ROOT / 'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/process/checked.py',
    _REPO_ROOT
    / 'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/process/execution.py',
    _REPO_ROOT / 'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/process/result.py',
)
_SCAN_ROOTS = (
    _REPO_ROOT / 'packages/di-effect-tooling/src/di_effect_tooling/repo',
    _REPO_ROOT / 'packages/di-effect-tooling/src/di_effect_tooling/workflow',
)

# ============================================================================
# Private Helpers
# ============================================================================


def _collect_forbidden_runtime_imports() -> List[str]:
    """Return production imports that still target deleted repo-runtime process facades."""
    violations: List[str] = []
    for scan_root in _SCAN_ROOTS:
        for path in sorted(scan_root.rglob('*.py')):
            rel_path = path.relative_to(_REPO_ROOT).as_posix()
            tree = ast.parse(read_text(path, encoding='utf-8'), filename=rel_path)
            for node in ast.walk(tree):
                module_name = _imported_module_name(node)
                if module_name not in _FORBIDDEN_IMPORT_MODULES:
                    continue
                violations.append(f'{rel_path}:{node.lineno}: {module_name}')
    return violations


def _imported_module_name(node: ast.AST) -> str:
    """Return one direct imported module name for deleted-facade checks."""
    if isinstance(node, ast.ImportFrom):
        return str(node.module or '')
    if isinstance(node, ast.Import):
        for alias in node.names:
            if alias.name in _FORBIDDEN_IMPORT_MODULES:
                return alias.name
    return ''


# ============================================================================
# Tests
# ============================================================================


def test_deleted_repo_runtime_process_facades_stay_absent() -> None:
    assert [path.as_posix() for path in _FORBIDDEN_MODULE_PATHS if path.exists()] == []


def test_repo_owned_code_does_not_import_deleted_process_facades() -> None:
    violations = _collect_forbidden_runtime_imports()

    assert violations == []
