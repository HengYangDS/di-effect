"""Tests for di_effect_tooling.repo.module.ownership."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.module.ownership as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_owned_path_matches_handles_directories_and_exact_files() -> None:
    assert module.owned_path_matches('pkg/demo.py', 'pkg/')
    assert module.owned_path_matches('pkg/demo.py', 'pkg/demo.py')
    assert not module.owned_path_matches('pkg/demo.py', 'pkg/other.py')


def test_best_module_scope_for_relpath_returns_longest_match() -> None:
    rows = [
        TestNamespace(module_scope_id='mod:demo.pkg', owned_paths=('pkg/',)),
        TestNamespace(module_scope_id='mod:demo.pkg.tools', owned_paths=('pkg/tools/',)),
    ]

    result = module.best_module_scope_for_relpath('pkg/tools/demo.py', rows)

    assert result.module_scope_id == 'mod:demo.pkg.tools'


def test_iter_scope_python_files_yields_unique_owned_python_files(tmp_path: Path) -> None:
    write_text_fixture(tmp_path / 'pkg' / 'demo.py')
    write_text_fixture(tmp_path / 'pkg' / 'nested' / 'inner.py')
    rows = [
        TestNamespace(owned_paths=('pkg/', 'pkg/demo.py')),
    ]

    result = [
        path.relative_to(tmp_path).as_posix()
        for path in module.iter_scope_python_files(tmp_path, rows)
    ]

    assert result == ['pkg/demo.py', 'pkg/nested/inner.py']
