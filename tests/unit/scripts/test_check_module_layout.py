"""Tests for explicit path resolution in check_module_layout."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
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


def test_run_emits_failure_report(monkeypatch, tmp_path, capsys):
    offender = tmp_path / 'packages' / 'demo.py'
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout, '_resolve_targets', lambda root: [tmp_path / 'packages']
    )
    monkeypatch.setattr(
        check_module_layout,
        '_collect_results',
        lambda root, schema, target_files, targets: (
            [(offender, ['Missing section dividers for module structure'])],
            [],
        ),
    )

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        paths=[],
        config_path=None,
        config_section=None,
        log_json=False,
    )
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Module Layout' in output
    assert 'Summary' in output
    assert 'Status' in output
    assert 'failed' in output
    assert 'Files' in output
    assert 'Issues' in output
    assert 'packages\\demo.py' in output or 'packages/demo.py' in output
    assert 'Missing section dividers for module structure' in output


def test_run_skips_when_no_explicit_python_files(monkeypatch, tmp_path):
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(check_module_layout, 'apply_cli_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(check_module_layout, 'configure_pycache_prefix', lambda root: None)
    monkeypatch.setattr(check_module_layout, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(check_module_layout, '_load_schema', lambda path: {})
    monkeypatch.setattr(check_module_layout, '_full_scan_allowed', lambda: True)
    monkeypatch.setattr(
        check_module_layout, '_resolve_targets', lambda root: [tmp_path / 'packages']
    )
    monkeypatch.setattr(
        check_module_layout, '_resolve_explicit_target_files', lambda root, paths: []
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_module_layout.run(  # type: ignore[misc]
        None,
        changed_only=False,
        base=None,
        head=None,
        cache=False,
        cache_path=None,
        paths=[Path('docs')],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Module layout skipped: no explicit Python files under target paths.']
