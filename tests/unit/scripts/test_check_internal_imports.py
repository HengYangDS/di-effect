"""Tests for scripts.checks.check_internal_imports compatibility wrapper."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import runpy
import sys
from pathlib import Path

# ============================================================================
# Helpers
# ============================================================================


def _load_module():
    return importlib.import_module('scripts.checks.check_internal_imports')


# ============================================================================
# Tests
# ============================================================================


def test_wrapper_returns_success_when_both_canonical_checks_pass(monkeypatch):
    module = _load_module()
    monkeypatch.setattr(module, '_package_import_main', lambda: 0)
    monkeypatch.setattr(module, '_module_dependency_main', lambda: 0)
    monkeypatch.setattr(module, '_import_boundary_main', lambda: 0)

    assert module.main() == 0


def test_wrapper_returns_failure_when_one_canonical_check_fails(monkeypatch):
    module = _load_module()
    monkeypatch.setattr(module, '_package_import_main', lambda: 1)
    monkeypatch.setattr(module, '_module_dependency_main', lambda: 0)
    monkeypatch.setattr(module, '_import_boundary_main', lambda: 0)

    assert module.main() == 1


def test_direct_script_loading_bootstraps_repo_root(monkeypatch):
    repo_root = Path(__file__).resolve().parents[3]
    script_path = repo_root / 'scripts' / 'checks' / 'check_internal_imports.py'
    original_sys_path = list(sys.path)
    filtered_sys_path = [str(script_path.parent)]
    for entry in original_sys_path:
        if not entry:
            continue
        try:
            if Path(entry).resolve() == repo_root:
                continue
        except OSError:
            pass
        filtered_sys_path.append(entry)
    monkeypatch.setattr(sys, 'path', filtered_sys_path)

    for module_name in (
        'scripts',
        'scripts.checks',
        'scripts.checks.check_import_boundary_contracts',
        'scripts.checks.check_internal_imports',
        'scripts.checks.check_module_dependency_contracts',
        'scripts.checks.check_package_import_contracts',
    ):
        monkeypatch.delitem(sys.modules, module_name, raising=False)

    namespace = runpy.run_path(str(script_path), run_name='__not_main__')

    assert callable(namespace['main'])
