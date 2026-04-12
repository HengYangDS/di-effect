"""Tests for scripts.checks.check_doc_imports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_doc_imports as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _write_module(root: Path, module_name: str, content: str) -> Path:
    src_root = root / 'packages' / 'demo' / 'src'
    parts = module_name.split('.')
    package_parts = parts[:-1]
    for index in range(len(package_parts)):
        package_dir = src_root.joinpath(*package_parts[: index + 1])
        package_dir.mkdir(parents=True, exist_ok=True)
        init_file = package_dir / '__init__.py'
        if not init_file.exists():
            init_file.write_text('', encoding='utf-8')
    module_file = src_root.joinpath(*parts).with_suffix('.py')
    module_file.parent.mkdir(parents=True, exist_ok=True)
    module_file.write_text(content, encoding='utf-8')
    return module_file


# ============================================================================
# Tests
# ============================================================================


def test_scan_markdown_flags_missing_module(tmp_path: Path) -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo.missing import Thing\n```\n',
        tmp_path,
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert 'import module `di_effect_demo.missing` does not exist' in issues[0]


def test_scan_markdown_flags_missing_symbol(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di_effect_demo.existing',
        'class Thing:\n    pass\n',
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo.existing import Missing\n```\n',
        tmp_path,
    )

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]
    assert 'from di_effect_demo.existing import Missing' in issues[0]


def test_scan_markdown_allows_package_submodule_imports(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di_effect_demo.attrs',
        'VALUE = 1\n',
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo import attrs\n```\n',
        tmp_path,
    )

    assert issues == []


def test_scan_markdown_allows_negative_example_context(tmp_path: Path) -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '\n'.join(
            [
                '```python',
                '# wrong import kept for migration note',
                'from di_effect_demo.missing import Thing',
                '```',
                '',
            ]
        ),
        tmp_path,
    )

    assert issues == []


def test_scan_markdown_allows_inline_negative_example_context(tmp_path: Path) -> None:
    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo.missing import Thing  # old import for migration note\n```\n',
        tmp_path,
    )

    assert issues == []


def test_scan_markdown_allows_conditional_export_symbols(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di_effect_demo.conditional',
        '\n'.join(
            [
                'FLAG = True',
                '',
                'if FLAG:',
                '    class Thing:',
                '        pass',
                '',
                'else:',
                '    Thing = object',
                '',
            ]
        ),
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo.conditional import Thing\n```\n',
        tmp_path,
    )

    assert issues == []


def test_scan_markdown_allows_try_guarded_exports(tmp_path: Path) -> None:
    _write_module(
        tmp_path,
        'di_effect_demo.compat',
        '\n'.join(
            [
                'try:',
                '    from functools import lru_cache as cache',
                'except ImportError:',
                '    def cache(fn):',
                '        return fn',
                '',
                'try:',
                '    from functools import cached_property',
                'except ImportError:',
                '    cached_property = property',
                '',
            ]
        ),
    )

    issues = module._scan_markdown(  # noqa: SLF001
        'README.md',
        '```python\nfrom di_effect_demo.compat import cache, cached_property\n```\n',
        tmp_path,
    )

    assert issues == []


def test_collect_issues_scans_explicit_markdown_targets(tmp_path: Path) -> None:
    md_path = _write(
        tmp_path / 'README.md',
        '```python\nfrom di_effect_demo.missing import Thing\n```\n',
    )

    issues = module._collect_issues(tmp_path, [md_path])  # noqa: SLF001

    assert len(issues) == 1
    assert 'README.md:2:' in issues[0]


def _prepare_cli_args(_ctx, **kwargs):
    return SimpleNamespace(paths=kwargs['paths'])


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path) -> None:
    messages = []
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=['docs'],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Doc import examples skipped: no markdown files to check.']


def test_run_emits_failure_report_when_import_examples_are_stale(
    monkeypatch, tmp_path: Path
) -> None:
    reports = []
    issues = [
        'README.md:2: import module `di_effect_demo.missing` does not exist in repository sources'
    ]

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_doc_paths',
        lambda *args, **kwargs: [tmp_path / 'README.md'],
    )
    monkeypatch.setattr(module, '_collect_issues', lambda root, md_paths: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=['docs'],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Doc import examples',
        issues=issues,
        hint='use real owning modules and symbols; do not document alias or non-existent imports',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Doc import examples'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_import_examples_are_valid(monkeypatch, tmp_path: Path) -> None:
    messages = []

    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(module, 'prepare_cli_args', _prepare_cli_args)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'resolve_doc_paths',
        lambda *args, **kwargs: [tmp_path / 'README.md'],
    )
    monkeypatch.setattr(module, '_collect_issues', lambda root, md_paths: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.run(  # type: ignore[misc]
        None,
        paths=['docs'],
        config_path=None,
        config_section=None,
        log_json=False,
    )

    assert exit_code == 0
    assert messages == ['Doc import examples passed.']
