"""Tests for pyproject layout normalization helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.packaging.pyproject_layout.normalization as mod
from tests._toml import write_toml_text_file

# ============================================================================
# Tests
# ============================================================================


def test_is_table_separator_true() -> None:
    assert mod._is_table_separator('| --- | :---: | ---: |') is True  # noqa: SLF001


def test_is_table_separator_false_no_pipe() -> None:
    assert mod._is_table_separator('not a table') is False  # noqa: SLF001


def test_is_table_separator_false_text_cols() -> None:
    assert mod._is_table_separator('| abc | def |') is False  # noqa: SLF001


def test_iter_package_table_rows_basic() -> None:
    lines = [
        '| Package | Stage |',
        '| --- | --- |',
        '| di-effect-core | Complete |',
        '| di-effect-data | Pending |',
        '',
    ]
    result = list(mod._iter_package_table_rows(lines))  # noqa: SLF001
    assert result == ['di-effect-core', 'di-effect-data']


def test_iter_package_table_rows_no_table() -> None:
    result = list(mod._iter_package_table_rows(['no table here']))  # noqa: SLF001
    assert result == []


def test_iter_package_table_rows_skips_separator_rows() -> None:
    lines = [
        '| Package | Stage |',
        '| --- | --- |',
        '| --- | --- |',
        '| di-effect-core | Done |',
    ]
    result = list(mod._iter_package_table_rows(lines))  # noqa: SLF001
    assert 'di-effect-core' in result


def test_merge_plan_order_empty_uses_default() -> None:
    result = mod._merge_plan_order([])  # noqa: SLF001
    assert result == list(mod._DEFAULT_INTERNAL_ORDER)  # noqa: SLF001


def test_merge_plan_order_preserves_input() -> None:
    order = ['di-effect-core', 'di-effect-data']
    result = mod._merge_plan_order(order)  # noqa: SLF001
    assert 'di-effect-core' in result
    assert 'di-effect-data' in result
    assert result.index('di-effect-core') < result.index('di-effect-data')


def test_load_ecosystem_order_without_plan_uses_package_topology(tmp_path: Path) -> None:
    policy_path = tmp_path / '.config' / 'tooling' / 'repo' / 'package_metadata.toml'
    policy_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        policy_path,
        '\n'.join(
            [
                '[defaults]',
                'canonical_package = "di-effect-core"',
                '',
                '[[package]]',
                'name = "di-effect-core"',
                'track = "shared"',
                'role = "kernel"',
                'disposition = "keep"',
                'reason = "kernel"',
                '',
                '[[package]]',
                'name = "di-effect-retired"',
                'track = "shared"',
                'role = "adapter"',
                'disposition = "fold"',
                'target = "di-effect-core"',
                'reason = "retired"',
                '',
                '[[package]]',
                'name = "di-effect-data"',
                'track = "capability"',
                'role = "subject"',
                'disposition = "keep"',
                'reason = "data subject"',
                '',
            ]
        )
        + '\n',
    )

    assert mod.load_ecosystem_order(tmp_path) == ['di-effect-core', 'di-effect-data']


def test_project_table_missing() -> None:
    with pytest.raises(TypeError):
        mod._project_table({}, Path('test.toml'))  # noqa: SLF001


def test_project_table_ok() -> None:
    data = {'project': {'name': 'test'}}
    result = mod._project_table(data, Path('test.toml'))  # noqa: SLF001
    assert result['name'] == 'test'


def test_render_pyproject_on_core_package() -> None:
    """Smoke test: render_pyproject on a real package in the repo."""
    from di_effect_tooling.repo.runtime.paths.root import repo_root

    root = repo_root()
    core_toml = root / 'packages' / 'di-effect-core' / 'pyproject.toml'
    if not core_toml.exists():
        pytest.skip('Core package pyproject not found')
    order = mod.load_ecosystem_order(root)
    result = mod.render_pyproject(core_toml, order)
    assert '[build-system]' in result
    assert '[project]' in result
    assert '[tool.hatch.build.targets.wheel.force-include]' in result
    assert '"../../LICENSE" = "LICENSE"' in result
    assert '[tool.hatch.build.targets.sdist.force-include]' in result
