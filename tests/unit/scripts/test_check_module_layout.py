"""Tests for explicit path resolution in check_module_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_module_layout

# ============================================================================
# Tests
# ============================================================================


def test_resolve_explicit_target_files_none_when_paths_missing(tmp_path):
    result = check_module_layout._resolve_explicit_target_files(tmp_path, [])  # noqa: SLF001
    assert result is None


def test_resolve_explicit_target_files_filters_non_target_roots(tmp_path):
    package_file = tmp_path / 'packages' / 'demo.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    non_target_file = tmp_path / 'docs' / 'guide.py'
    non_target_file.parent.mkdir(parents=True, exist_ok=True)
    non_target_file.write_text('VALUE = 2\n', encoding='utf-8')

    result = check_module_layout._resolve_explicit_target_files(  # noqa: SLF001
        tmp_path,
        [Path('packages/demo.py'), Path('docs/guide.py')],
    )

    assert result == [package_file.resolve()]


def test_resolve_explicit_target_files_supports_directory_inputs(tmp_path):
    package_dir = tmp_path / 'packages' / 'demo'
    package_dir.mkdir(parents=True, exist_ok=True)
    alpha = package_dir / 'alpha.py'
    alpha.write_text('VALUE = 1\n', encoding='utf-8')
    beta = package_dir / 'beta.py'
    beta.write_text('VALUE = 2\n', encoding='utf-8')
    readme = package_dir / 'README.md'
    readme.write_text('# demo\n', encoding='utf-8')

    result = check_module_layout._resolve_explicit_target_files(  # noqa: SLF001
        tmp_path,
        [Path('packages/demo')],
    )

    assert result == [alpha.resolve(), beta.resolve()]


def test_section_order_normalizes_descriptive_test_sections():
    divider = check_module_layout.DIVIDER_LINE
    schema = check_module_layout._load_schema(check_module_layout.SCHEMA_PATH)  # noqa: SLF001
    lines = [
        divider,
        '# Imports',
        divider,
        '',
        'import pytest',
        '',
        divider,
        '# _helper_under_test',
        divider,
        '',
        'def test_example():',
        '    assert True',
    ]

    result = check_module_layout._section_order_violations(lines, 'test', schema)  # noqa: SLF001

    assert result == []
