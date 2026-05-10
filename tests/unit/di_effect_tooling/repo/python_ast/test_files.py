"""Tests for di_effect_tooling.repo.python_ast.files."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Iterable
from typing import Iterator
from typing import Optional

import pytest

import di_effect_tooling.repo.python_ast.files as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_python_ast_issues_yields_collector_results(tmp_path: Path) -> None:
    path = tmp_path / 'pkg' / 'module.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('value = 1\n', encoding='utf-8')

    issues = module.collect_python_ast_issues(
        tmp_path,
        target_paths=[path],
        collector=lambda parsed: [parsed.rel_path_text],
    )

    assert issues == ['pkg/module.py']


def test_collect_python_ast_issues_reports_parse_errors(tmp_path: Path) -> None:
    path = tmp_path / 'pkg' / 'broken.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('def broken(:\n', encoding='utf-8')

    issues = module.collect_python_ast_issues(
        tmp_path,
        target_paths=[path],
        collector=lambda _parsed: [],
    )

    assert len(issues) == 1
    assert issues[0].startswith('pkg/broken.py: parse error: ')


def test_collect_python_ast_issues_skips_missing_files(tmp_path: Path) -> None:
    path = tmp_path / 'pkg' / 'module.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('value = 1\n', encoding='utf-8')
    missing = tmp_path / 'pkg' / 'deleted.py'

    issues = module.collect_python_ast_issues(
        tmp_path,
        target_paths=[missing, path],
        collector=lambda parsed: [parsed.rel_path_text],
    )

    assert issues == ['pkg/module.py']


def test_collect_python_ast_issues_reuses_parse_cache(tmp_path: Path) -> None:
    path = tmp_path / 'pkg' / 'module.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('value = 1\n', encoding='utf-8')
    cache = module.ParsedPythonModuleCache(tmp_path)

    issues = module.collect_python_ast_issues(
        tmp_path,
        target_paths=[path, path],
        collector=lambda parsed: [parsed.rel_path_text],
        module_cache=cache,
    )

    assert issues == ['pkg/module.py', 'pkg/module.py']
    assert cache.parse(path) is cache.parse(path)


def test_parsed_python_module_cache_reuses_source_for_later_parse(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / 'pkg' / 'module.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('value = 1\n', encoding='utf-8')
    calls = []
    real_read_text = module.read_text

    def _read_text_spy(
        source: object,
        *,
        encoding: str = 'utf-8',
        errors: Optional[str] = None,
    ) -> str:
        calls.append(source)
        return real_read_text(source, encoding=encoding, errors=errors)

    monkeypatch.setattr(module, 'read_text', _read_text_spy)
    cache = module.ParsedPythonModuleCache(tmp_path)

    assert cache.source(path) == 'value = 1\n'
    assert cache.parse(path).source == 'value = 1\n'
    assert calls == [path]


def test_parsed_python_module_cache_reuses_source_for_token_checks(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / 'pkg' / 'module.py'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('value = read_text(path)\n', encoding='utf-8')
    calls = []
    real_read_text = module.read_text

    def _read_text_spy(
        source: object,
        *,
        encoding: str = 'utf-8',
        errors: Optional[str] = None,
    ) -> str:
        calls.append(source)
        return real_read_text(source, encoding=encoding, errors=errors)

    monkeypatch.setattr(module, 'read_text', _read_text_spy)
    cache = module.ParsedPythonModuleCache(tmp_path)

    assert cache.source_contains(path, 'read_text')
    assert cache.source_contains_any(path, ('missing', 'value'))
    assert cache.source_contains_all(path, ('value', 'read_text'))
    assert not cache.source_contains(path, 'write_text')
    assert calls == [path]


def test_parsed_python_module_cache_reuses_repo_path_sets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    path = tmp_path / 'pkg' / 'module.py'
    calls = []

    def _iter_paths_spy(
        root: Path,
        rel_roots: Iterable[Path],
        *,
        include_extensionless_roots: Iterable[Path] = (),
    ) -> Iterator[Path]:
        calls.append((root, rel_roots, include_extensionless_roots))
        return iter((path,))

    monkeypatch.setattr(module, 'iter_repo_python_paths', _iter_paths_spy)
    cache = module.ParsedPythonModuleCache(tmp_path)

    assert cache.repo_python_paths([Path('pkg')]) == (path,)
    assert cache.repo_python_paths([Path('pkg')]) == (path,)
    assert len(calls) == 1
