"""Tests for di_effect_tooling.repo.module_scope_analysis."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.repo.module_scope_analysis as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str = 'VALUE = 1\n') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_owned_path_matches_handles_directories_and_exact_files() -> None:
    assert module.owned_path_matches('pkg/demo.py', 'pkg/')
    assert module.owned_path_matches('pkg/demo.py', 'pkg/demo.py')
    assert not module.owned_path_matches('pkg/demo.py', 'pkg/other.py')


def test_best_module_scope_for_relpath_returns_longest_match() -> None:
    rows = [
        SimpleNamespace(module_scope_id='mod:demo.pkg', owned_paths=('pkg/',)),
        SimpleNamespace(module_scope_id='mod:demo.pkg.tools', owned_paths=('pkg/tools/',)),
    ]

    result = module.best_module_scope_for_relpath('pkg/tools/demo.py', rows)

    assert result.module_scope_id == 'mod:demo.pkg.tools'


def test_iter_scope_python_files_yields_unique_owned_python_files(tmp_path: Path) -> None:
    _write(tmp_path / 'pkg' / 'demo.py')
    _write(tmp_path / 'pkg' / 'nested' / 'inner.py')
    rows = [
        SimpleNamespace(owned_paths=('pkg/', 'pkg/demo.py')),
    ]

    result = [
        path.relative_to(tmp_path).as_posix()
        for path in module.iter_scope_python_files(tmp_path, rows)
    ]

    assert result == ['pkg/demo.py', 'pkg/nested/inner.py']
