"""Tests for pyproject layout formatting helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.packaging.pyproject_layout.formatting as formatting

# ============================================================================
# Tests
# ============================================================================


def test_toml_str_basic() -> None:
    assert formatting._toml_str('hello') == '"hello"'  # noqa: SLF001


def test_toml_str_escapes() -> None:
    assert formatting._toml_str('a "b" c') == '"a \\"b\\" c"'  # noqa: SLF001


def test_major() -> None:
    result = formatting._major('Build')  # noqa: SLF001
    assert len(result) == 3
    assert '# Build' in result[1]


def test_minor() -> None:
    result = formatting._minor('Deps', indent=2)  # noqa: SLF001
    assert len(result) == 3
    assert result[1].startswith('  # Deps')


def test_format_authors_single() -> None:
    authors = [{'name': 'Alice', 'email': 'alice@example.com'}]
    result = formatting._format_authors(authors)  # noqa: SLF001
    assert len(result) == 1
    assert 'Alice' in result[0]
    assert 'alice@example.com' in result[0]


def test_format_authors_name_only() -> None:
    authors = [{'name': 'Bob'}]
    result = formatting._format_authors(authors)  # noqa: SLF001
    assert 'Bob' in result[0]
    assert 'email' not in result[0]


def test_format_authors_multiple() -> None:
    authors = [{'name': 'A'}, {'name': 'B'}]
    result = formatting._format_authors(authors)  # noqa: SLF001
    assert result[0] == 'authors = ['
    assert result[-1] == ']'


def test_format_authors_empty() -> None:
    result = formatting._format_authors([])  # noqa: SLF001
    assert result == ['authors = []']


def test_format_authors_not_list() -> None:
    with pytest.raises(TypeError):
        formatting._format_authors('not a list')  # noqa: SLF001


def test_format_authors_missing_name() -> None:
    with pytest.raises(TypeError):
        formatting._format_authors([{'email': 'x@y.com'}])  # noqa: SLF001


def test_format_authors_empty_name() -> None:
    with pytest.raises(TypeError):
        formatting._format_authors([{'name': ''}])  # noqa: SLF001


def test_format_authors_empty_email() -> None:
    with pytest.raises(TypeError):
        formatting._format_authors([{'name': 'A', 'email': ''}])  # noqa: SLF001


def test_format_authors_non_dict_entry() -> None:
    result = formatting._format_authors(['plain-string'])  # noqa: SLF001
    assert 'plain-string' in result[0]


def test_collect_group() -> None:
    deps = ['numpy>=1.0', 'pandas>=2.0', 'requests>=3.0']
    collected, remaining = formatting._collect_group(deps, ['numpy', 'pandas'])  # noqa: SLF001
    assert len(collected) == 2
    assert len(remaining) == 1


def test_variant_bias_no_marker() -> None:
    assert formatting._variant_bias('pkg>=1.0') == 'none'  # noqa: SLF001


def test_variant_bias_with_python_version_lt() -> None:
    assert formatting._variant_bias('pkg>=1; python_version < "3.12"') == 'baseline'  # noqa: SLF001


def test_variant_bias_with_python_version_gt() -> None:
    assert formatting._variant_bias('pkg>=1; python_version >= "3.12"') == 'modern'  # noqa: SLF001


def test_order_variants_baseline_modern() -> None:
    deps = [
        'pkg>=1; python_version >= "3.12"',
        'pkg>=1; python_version < "3.12"',
    ]
    result = formatting._order_variants(deps)  # noqa: SLF001
    assert 'python_version <' in result[0]


def test_order_variants_single_returns_as_is() -> None:
    deps = ['pkg>=1']
    result = formatting._order_variants(deps)  # noqa: SLF001
    assert result == ['pkg>=1']


def test_order_variants_prefers_baseline_first() -> None:
    deps = [
        "foo==1.0; python_version < '3.7'",
        "foo>=1.0; python_version >= '3.7'",
    ]

    assert formatting._order_variants(deps) == [
        "foo==1.0; python_version < '3.7'",
        "foo>=1.0; python_version >= '3.7'",
    ]


def test_order_variants_keeps_original_when_mixed_markers() -> None:
    deps = [
        "foo==1.0; python_version < '3.7'",
        "foo==1.0; sys_platform == 'win32'",
    ]

    assert formatting._order_variants(deps) == deps


def test_order_optional_items_preserves_first_seen_order() -> None:
    items = ['zlib>=1', 'aiohttp>=1']
    result = formatting._order_optional_items(items)  # noqa: SLF001
    assert result[0] == 'zlib>=1'
    assert result[1] == 'aiohttp>=1'


def test_normalize_internal() -> None:
    deps = ['di-effect-data>=1', 'external>=2', 'di-effect-core>=1']
    order = ['di-effect-core', 'di-effect-data']
    result = formatting._normalize_internal(deps, order)  # noqa: SLF001
    internal_names = [d for d in result if 'di-effect' in d]
    assert 'di-effect-core' in internal_names[0]


def test_group_other() -> None:
    deps = ['numpy>=1', 'pandas>=2']
    result = formatting._group_other(deps)  # noqa: SLF001
    assert len(result) == 2


def test_require_mapping_key_missing() -> None:
    with pytest.raises(ValueError):
        formatting._require_mapping_key({}, 'name', Path('test.toml'))  # noqa: SLF001


def test_require_str_missing() -> None:
    with pytest.raises(ValueError):
        formatting._require_str({}, 'name', Path('test.toml'))  # noqa: SLF001


def test_require_str_not_string() -> None:
    with pytest.raises(ValueError):
        formatting._require_str({'name': 42}, 'name', Path('test.toml'))  # noqa: SLF001


def test_project_core_fields() -> None:
    project = {
        'name': 'di-effect-test',
        'version': '0.1.0',
        'description': 'Test package',
        'requires-python': '>=3.12',
    }
    name, version, _desc, _py = formatting._project_core_fields(project, Path('test.toml'))  # noqa: SLF001
    assert name == 'di-effect-test'
    assert version == '0.1.0'


def test_render_readme_line_string() -> None:
    result = formatting._render_readme_line('README.md', Path('test.toml'))  # noqa: SLF001
    assert 'readme' in result.lower()


def test_render_readme_line_dict() -> None:
    result = formatting._render_readme_line(  # noqa: SLF001
        {'file': 'README.md', 'content-type': 'text/markdown'},
        Path('test.toml'),
    )
    assert 'readme' in result.lower()


def test_render_readme_line_none_raises() -> None:
    with pytest.raises(TypeError):
        formatting._render_readme_line(None, Path('test.toml'))  # noqa: SLF001


def test_render_license_line_string() -> None:
    result = formatting._render_license_line('MIT', Path('test.toml'))  # noqa: SLF001
    assert 'license' in result.lower()


def test_render_license_line_dict_with_text() -> None:
    result = formatting._render_license_line({'text': 'MIT'}, Path('test.toml'))  # noqa: SLF001
    assert 'license' in result.lower()


def test_render_license_line_none_raises() -> None:
    with pytest.raises(TypeError):
        formatting._render_license_line(None, Path('test.toml'))  # noqa: SLF001


def test_format_dependencies_empty() -> None:
    result = formatting._format_dependencies('test-pkg', [], [])  # noqa: SLF001
    assert any('dependencies' in line for line in result)


def test_format_dependencies_with_internal() -> None:
    deps = ['di-effect-core>=0.1', 'numpy>=1.0']
    order = ['di-effect-core']
    result = formatting._format_dependencies('test-pkg', deps, order)  # noqa: SLF001
    text = '\n'.join(result)
    assert 'di-effect-core' in text
    assert 'numpy' in text


def test_format_scripts_empty() -> None:
    result = formatting._format_scripts({})  # noqa: SLF001
    assert isinstance(result, list)


def test_format_scripts_with_entries() -> None:
    scripts = {'mycli': 'mypackage:main'}
    result = formatting._format_scripts(scripts)  # noqa: SLF001
    text = '\n'.join(result)
    assert 'mycli' in text
    assert 'mypackage:main' in text


def test_format_optional_empty() -> None:
    result = formatting._format_optional('test-pkg', {})  # noqa: SLF001
    assert result == []


def test_format_optional_with_groups() -> None:
    optional = {'dev': ['pytest>=7.0', 'ruff>=0.1']}
    result = formatting._format_optional('test-pkg', optional)  # noqa: SLF001
    text = '\n'.join(result)
    assert 'dev' in text
    assert 'pytest' in text
