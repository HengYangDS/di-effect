"""Tests for di_effect_tooling.repo.policy.checks.cli.portability.capability_authority."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.portability.capability_authority as module
from tests._factories import write_text_fixture

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_module_import_passthrough_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_foundation.packaging.distribution import entry_points\n\n'
            'def load_plugins(group):\n'
            '    return entry_points(group=group)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_foundation.packaging.distribution.entry_points': 'python_portability.metadata'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert (
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:load_plugins'
        '->di_effect_foundation.packaging.distribution.entry_points'
    ) in issues


def test_collect_issues_flags_local_import_passthrough_wrapper(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'def _map_backend(value=None):\n'
            '    from di_effect_foundation.runtime.map_backend import map_backend\n\n'
            '    return map_backend(value)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_foundation.runtime.map_backend.map_backend': 'python_portability.map_backend'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert (
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:_map_backend'
        '->di_effect_foundation.runtime.map_backend.map_backend'
    ) in issues


def test_collect_issues_skips_non_passthrough_wrapper(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_foundation.packaging.distribution import entry_points\n\n'
            'def load_plugins(group):\n'
            '    normalized = str(group).strip()\n'
            '    return entry_points(group=normalized)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_foundation.packaging.distribution.entry_points': 'python_portability.metadata'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_skips_ast_for_files_without_authority_tokens(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        ('def normalize(value):\n    return str(value).strip()\n'),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_foundation.packaging.distribution.entry_points': 'python_portability.metadata'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    def _unexpected_parse(*_args: object, **_kwargs: object) -> object:
        raise AssertionError('AST parse should be skipped when no authority token exists')

    monkeypatch.setattr(module.ast, 'parse', _unexpected_parse)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_entire_transitive_wrapper_chain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_foundation.runtime.map_backend import map_backend\n\n'
            'def build_backend(value=None):\n'
            '    return map_backend(value)\n\n'
            'def to_backend(value):\n'
            '    return build_backend(value)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_foundation.runtime.map_backend.map_backend': 'python_portability.map_backend'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:build_backend'
        '->di_effect_foundation.runtime.map_backend.map_backend',
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:to_backend'
        '->di_effect_foundation.runtime.map_backend.map_backend',
    ]


def test_collect_issues_flags_retired_map_backend_alias_imports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    write_text_fixture(
        tmp_path / 'packages' / 'sample_pkg' / 'sample.py',
        (
            'from di_effect_foundation.runtime.map_backend import MapBackend as PMap\n'
            'from di_effect_foundation.runtime.map_backend import map_backend as pmap\n'
            'import di_effect_foundation.runtime.map_backend as pmap_mod\n'
        ),
    )
    monkeypatch.setattr(module, 'CANONICAL_TARGETS', {})
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'retired_capability_alias:packages/sample_pkg/sample.py:1:PMap'
        '->di_effect_foundation.runtime.map_backend.MapBackend',
        'retired_capability_alias:packages/sample_pkg/sample.py:2:pmap'
        '->di_effect_foundation.runtime.map_backend.map_backend',
        'retired_capability_alias:packages/sample_pkg/sample.py:3:pmap_mod'
        '->di_effect_foundation.runtime.map_backend',
    ]


def test_collect_issues_skips_missing_scan_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    existing_path = tmp_path / 'packages' / 'sample_pkg' / 'sample.py'
    missing_path = tmp_path / 'packages' / 'sample_pkg' / 'deleted.py'
    write_text_fixture(
        existing_path,
        (
            'from di_effect_foundation.packaging.distribution import entry_points\n\n'
            'def load_plugins(group):\n'
            '    return entry_points(group=group)\n'
        ),
    )
    monkeypatch.setattr(
        module,
        '_iter_scan_paths',
        lambda _root: [existing_path, missing_path],
    )
    monkeypatch.setattr(
        module,
        'CANONICAL_TARGETS',
        {'di_effect_foundation.packaging.distribution.entry_points': 'python_portability.metadata'},
    )
    monkeypatch.setattr(module, 'OWNER_PATHS', frozenset())

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'redundant_capability_wrapper:packages/sample_pkg/sample.py:load_plugins'
        '->di_effect_foundation.packaging.distribution.entry_points'
    ]
