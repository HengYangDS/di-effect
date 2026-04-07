"""Tests for pyproject layout helpers across packaging modules."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.packaging._pyproject_layout_support as _pyproject_layout_support
import di_effect_tooling.packaging.pyproject_layout as mod

# ============================================================================
# _is_table_separator
# ============================================================================


def test_is_table_separator_true():
    assert mod._is_table_separator('| --- | :---: | ---: |') is True  # noqa: SLF001


def test_is_table_separator_false_no_pipe():
    assert mod._is_table_separator('not a table') is False  # noqa: SLF001


def test_is_table_separator_false_text_cols():
    assert mod._is_table_separator('| abc | def |') is False  # noqa: SLF001


# ============================================================================
# _iter_package_table_rows
# ============================================================================


def test_iter_package_table_rows_basic():
    lines = [
        '| Package | Stage |',
        '| --- | --- |',
        '| di-effect-core | Complete |',
        '| di-effect-data | Pending |',
        '',
    ]
    result = list(mod._iter_package_table_rows(lines))  # noqa: SLF001
    assert result == ['di-effect-core', 'di-effect-data']


def test_iter_package_table_rows_no_table():
    result = list(mod._iter_package_table_rows(['no table here']))  # noqa: SLF001
    assert result == []


def test_iter_package_table_rows_skips_separator_rows():
    lines = [
        '| Package | Stage |',
        '| --- | --- |',
        '| --- | --- |',
        '| di-effect-core | Done |',
    ]
    result = list(mod._iter_package_table_rows(lines))  # noqa: SLF001
    assert 'di-effect-core' in result


# ============================================================================
# _merge_plan_order
# ============================================================================


def test_merge_plan_order_empty_uses_default():
    result = mod._merge_plan_order([])  # noqa: SLF001
    assert result == list(mod.DEFAULT_INTERNAL_ORDER)


def test_merge_plan_order_preserves_input():
    order = ['di-effect-core', 'di-effect-data']
    result = mod._merge_plan_order(order)  # noqa: SLF001
    assert 'di-effect-core' in result
    assert 'di-effect-data' in result
    assert result.index('di-effect-core') < result.index('di-effect-data')


# ============================================================================
# _toml_str
# ============================================================================


def test_toml_str_basic():
    assert _pyproject_layout_support._toml_str('hello') == '"hello"'  # noqa: SLF001


def test_toml_str_escapes():
    assert _pyproject_layout_support._toml_str('a "b" c') == '"a \\"b\\" c"'  # noqa: SLF001


# ============================================================================
# _major / _minor
# ============================================================================


def test_major():
    result = _pyproject_layout_support._major('Build')  # noqa: SLF001
    assert len(result) == 3
    assert '# Build' in result[1]


def test_minor():
    result = _pyproject_layout_support._minor('Deps', indent=2)  # noqa: SLF001
    assert len(result) == 3
    assert result[1].startswith('  # Deps')


# ============================================================================
# _format_authors
# ============================================================================


def test_format_authors_single():
    authors = [{'name': 'Alice', 'email': 'alice@example.com'}]
    result = _pyproject_layout_support._format_authors(authors)  # noqa: SLF001
    assert len(result) == 1
    assert 'Alice' in result[0]
    assert 'alice@example.com' in result[0]


def test_format_authors_name_only():
    authors = [{'name': 'Bob'}]
    result = _pyproject_layout_support._format_authors(authors)  # noqa: SLF001
    assert 'Bob' in result[0]
    assert 'email' not in result[0]


def test_format_authors_multiple():
    authors = [{'name': 'A'}, {'name': 'B'}]
    result = _pyproject_layout_support._format_authors(authors)  # noqa: SLF001
    assert result[0] == 'authors = ['
    assert result[-1] == ']'


def test_format_authors_empty():
    result = _pyproject_layout_support._format_authors([])  # noqa: SLF001
    assert result == ['authors = []']


def test_format_authors_not_list():
    with pytest.raises(TypeError):
        _pyproject_layout_support._format_authors('not a list')  # noqa: SLF001


def test_format_authors_missing_name():
    with pytest.raises(TypeError):
        _pyproject_layout_support._format_authors([{'email': 'x@y.com'}])  # noqa: SLF001


def test_format_authors_empty_name():
    with pytest.raises(TypeError):
        _pyproject_layout_support._format_authors([{'name': ''}])  # noqa: SLF001


def test_format_authors_empty_email():
    with pytest.raises(TypeError):
        _pyproject_layout_support._format_authors([{'name': 'A', 'email': ''}])  # noqa: SLF001


def test_format_authors_non_dict_entry():
    result = _pyproject_layout_support._format_authors(['plain-string'])  # noqa: SLF001
    assert 'plain-string' in result[0]


# ============================================================================
# _collect_group
# ============================================================================


def test_collect_group():
    deps = ['numpy>=1.0', 'pandas>=2.0', 'requests>=3.0']
    collected, remaining = _pyproject_layout_support._collect_group(deps, ['numpy', 'pandas'])  # noqa: SLF001
    assert len(collected) == 2
    assert len(remaining) == 1


# ============================================================================
# _variant_bias / _order_variants
# ============================================================================


def test_variant_bias_no_marker():
    assert _pyproject_layout_support._variant_bias('pkg>=1.0') == 'none'  # noqa: SLF001


def test_variant_bias_with_python_version_lt():
    assert _pyproject_layout_support._variant_bias('pkg>=1; python_version < "3.12"') == 'baseline'  # noqa: SLF001


def test_variant_bias_with_python_version_gt():
    assert _pyproject_layout_support._variant_bias('pkg>=1; python_version >= "3.12"') == 'modern'  # noqa: SLF001


def test_order_variants_baseline_modern():
    deps = [
        'pkg>=1; python_version >= "3.12"',
        'pkg>=1; python_version < "3.12"',
    ]
    result = _pyproject_layout_support._order_variants(deps)  # noqa: SLF001
    assert 'python_version <' in result[0]


def test_order_variants_single_returns_as_is():
    deps = ['pkg>=1']
    result = _pyproject_layout_support._order_variants(deps)  # noqa: SLF001
    assert result == ['pkg>=1']


# ============================================================================
# _order_optional_items
# ============================================================================


def test_order_optional_items_preserves_first_seen_order():
    items = ['zlib>=1', 'aiohttp>=1']
    result = _pyproject_layout_support._order_optional_items(items)  # noqa: SLF001
    # _order_optional_items preserves first-seen order, not alphabetical
    assert result[0] == 'zlib>=1'
    assert result[1] == 'aiohttp>=1'


# ============================================================================
# _normalize_internal
# ============================================================================


def test_normalize_internal():
    deps = ['di-effect-data>=1', 'external>=2', 'di-effect-core>=1']
    order = ['di-effect-core', 'di-effect-data']
    result = _pyproject_layout_support._normalize_internal(deps, order)  # noqa: SLF001
    internal_names = [d for d in result if 'di-effect' in d]
    assert 'di-effect-core' in internal_names[0]


# ============================================================================
# _group_other
# ============================================================================


def test_group_other():
    deps = ['numpy>=1', 'pandas>=2']
    result = _pyproject_layout_support._group_other(deps)  # noqa: SLF001
    assert len(result) == 2


# ============================================================================
# _project_table / _require_mapping_key / _require_str
# ============================================================================


def test_project_table_missing():
    with pytest.raises(TypeError):
        mod._project_table({}, Path('test.toml'))  # noqa: SLF001


def test_project_table_ok():
    data = {'project': {'name': 'test'}}
    result = mod._project_table(data, Path('test.toml'))  # noqa: SLF001
    assert result['name'] == 'test'


def test_require_mapping_key_missing():
    with pytest.raises(ValueError):
        _pyproject_layout_support._require_mapping_key({}, 'name', Path('test.toml'))  # noqa: SLF001


def test_require_str_missing():
    with pytest.raises(ValueError):
        _pyproject_layout_support._require_str({}, 'name', Path('test.toml'))  # noqa: SLF001


def test_require_str_not_string():
    with pytest.raises(ValueError):
        _pyproject_layout_support._require_str({'name': 42}, 'name', Path('test.toml'))  # noqa: SLF001


# ============================================================================
# _project_core_fields
# ============================================================================


def test_project_core_fields():
    project = {
        'name': 'di-effect-test',
        'version': '0.1.0',
        'description': 'Test package',
        'requires-python': '>=3.12',
    }
    name, version, _desc, _py = _pyproject_layout_support._project_core_fields(
        project, Path('test.toml')
    )  # noqa: SLF001
    assert name == 'di-effect-test'
    assert version == '0.1.0'


# ============================================================================
# _render_readme_line / _render_license_line
# ============================================================================


def test_render_readme_line_string():
    result = _pyproject_layout_support._render_readme_line('README.md', Path('test.toml'))  # noqa: SLF001
    assert 'readme' in result.lower()


def test_render_readme_line_dict():
    result = _pyproject_layout_support._render_readme_line(  # noqa: SLF001
        {'file': 'README.md', 'content-type': 'text/markdown'},
        Path('test.toml'),
    )
    assert 'readme' in result.lower()


def test_render_readme_line_none_raises():
    with pytest.raises(TypeError):
        _pyproject_layout_support._render_readme_line(None, Path('test.toml'))  # noqa: SLF001


def test_render_license_line_string():
    result = _pyproject_layout_support._render_license_line('MIT', Path('test.toml'))  # noqa: SLF001
    assert 'license' in result.lower()


def test_render_license_line_dict_with_text():
    result = _pyproject_layout_support._render_license_line({'text': 'MIT'}, Path('test.toml'))  # noqa: SLF001
    assert 'license' in result.lower()


def test_render_license_line_none_raises():
    with pytest.raises(TypeError):
        _pyproject_layout_support._render_license_line(None, Path('test.toml'))  # noqa: SLF001


# ============================================================================
# render_pyproject (integration via real pyproject)
# ============================================================================


def test_render_pyproject_on_core_package():
    """Smoke test: render_pyproject on a real package in the repo."""
    from di_effect_tooling.repo.root import repo_root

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


# ============================================================================
# _format_dependencies
# ============================================================================


def test_format_dependencies_empty():
    result = _pyproject_layout_support._format_dependencies('test-pkg', [], [])  # noqa: SLF001
    assert any('dependencies' in line for line in result)


def test_format_dependencies_with_internal():
    deps = ['di-effect-core>=0.1', 'numpy>=1.0']
    order = ['di-effect-core']
    result = _pyproject_layout_support._format_dependencies('test-pkg', deps, order)  # noqa: SLF001
    text = '\n'.join(result)
    assert 'di-effect-core' in text
    assert 'numpy' in text


# ============================================================================
# _format_scripts
# ============================================================================


def test_format_scripts_empty():
    result = _pyproject_layout_support._format_scripts({})  # noqa: SLF001
    # Empty scripts may still return section headers
    assert isinstance(result, list)


def test_format_scripts_with_entries():
    scripts = {'mycli': 'mypackage:main'}
    result = _pyproject_layout_support._format_scripts(scripts)  # noqa: SLF001
    text = '\n'.join(result)
    assert 'mycli' in text
    assert 'mypackage:main' in text


# ============================================================================
# _format_optional
# ============================================================================


def test_format_optional_empty():
    result = _pyproject_layout_support._format_optional('test-pkg', {})  # noqa: SLF001
    assert result == []


def test_format_optional_with_groups():
    optional = {'dev': ['pytest>=7.0', 'ruff>=0.1']}
    result = _pyproject_layout_support._format_optional('test-pkg', optional)  # noqa: SLF001
    text = '\n'.join(result)
    assert 'dev' in text
    assert 'pytest' in text
