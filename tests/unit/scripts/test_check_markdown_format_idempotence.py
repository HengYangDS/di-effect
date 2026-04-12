"""Tests for scripts.checks.check_markdown_format_idempotence."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.docs.mdformat as mdformat_utils  # noqa: PLR0402
from scripts.checks import check_markdown_format_idempotence

# ============================================================================
# Tests
# ============================================================================


def test_protect_restore_math_blocks_roundtrip():
    text = 'A\n\n$$\na = b + c\n$$\n\nB\n'
    protected, blocks = mdformat_utils._protect_math_blocks(text)  # noqa: SLF001
    restored = mdformat_utils._restore_math_blocks(protected, blocks)  # noqa: SLF001
    assert restored == text


def test_is_idempotent_for_basic_markdown(tmp_path: Path, monkeypatch):
    path = tmp_path / 'sample.md'
    path.write_text(
        '# Header\n\n```python\nfrom typing import Any\n\n\nclass X:\n    pass\n```\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'format_markdown',
        lambda *_args, **_kwargs: (
            '# Header\n\n```python\nfrom typing import Any\n\nclass X:\n    pass\n```\n'
        ),
    )

    assert check_markdown_format_idempotence._is_idempotent(path=path, config_dir=None)  # noqa: SLF001


def test_format_once_raises_when_mdformat_runtime_is_missing(tmp_path: Path, monkeypatch):
    path = tmp_path / 'sample.md'
    content = '# Header\n\nBody\n'
    path.write_text(content, encoding='utf-8')

    def _raise_missing_opts(*_args, **_kwargs):
        raise RuntimeError('mdformat runtime unavailable')

    monkeypatch.setattr(check_markdown_format_idempotence, 'format_markdown', _raise_missing_opts)
    with pytest.raises(RuntimeError, match='mdformat runtime unavailable'):
        check_markdown_format_idempotence._format_once(  # noqa: SLF001
            path=path,
            content=content,
            config_dir=None,
        )


def test_run_emits_failure_report_when_formatter_runtime_is_missing(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(check_markdown_format_idempotence, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_mdformat_config_dir',
        lambda root: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_ensure_formatter_runtime',
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError('mdformat runtime unavailable')),
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_format_idempotence._run(SimpleNamespace(paths=[Path('docs')]))  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Markdown format idempotence',
        rows=[('Files checked', 0), ('Formatter errors', 1)],
        issues=['mdformat runtime unavailable'],
        hint=(
            'repair the active interpreter with '
            '"python -m scripts.checks.check_dev_toolchain_runtime --repair" '
            'before checking markdown idempotence'
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown format idempotence'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_skips_when_no_markdown_files(monkeypatch, tmp_path: Path):
    messages = []
    monkeypatch.setattr(check_markdown_format_idempotence, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_doc_paths',
        lambda *args, **kwargs: [],
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_format_idempotence._run(  # noqa: SLF001
        check_markdown_format_idempotence.SimpleNamespace(paths=[Path('docs')])
    )

    assert exit_code == 0
    assert messages == ['Markdown format idempotence skipped: no markdown files to check.']


def test_run_emits_failure_report_when_formatter_errors_occur(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(check_markdown_format_idempotence, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_mdformat_config_dir',
        lambda root: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_ensure_formatter_runtime',
        lambda **kwargs: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_is_idempotent',
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError('formatter crashed')),
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_format_idempotence._run(SimpleNamespace(paths=[Path('docs')]))  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Markdown format idempotence',
        rows=[('Files checked', 1), ('Formatter errors', 1)],
        issues=['docs/guide.md: formatter crashed'],
        hint=(
            'repair the active interpreter with '
            '"python -m scripts.checks.check_dev_toolchain_runtime --repair" '
            'or fix formatter runtime errors before checking markdown idempotence'
        ),
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown format idempotence'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_failure_report_when_markdown_is_not_idempotent(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(check_markdown_format_idempotence, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_mdformat_config_dir',
        lambda root: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_ensure_formatter_runtime',
        lambda **kwargs: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_is_idempotent',
        lambda **kwargs: False,
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = check_markdown_format_idempotence._run(SimpleNamespace(paths=[Path('docs')]))  # noqa: SLF001

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Markdown format idempotence',
        rows=[('Files checked', 1), ('Non-idempotent files', 1)],
        issues=['docs/guide.md'],
        hint='run the canonical markdown formatter and commit the normalized output',
        issue_title='Files',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Markdown format idempotence'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_markdown_is_idempotent(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'docs' / 'guide.md'

    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(check_markdown_format_idempotence, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_doc_paths',
        lambda *args, **kwargs: [doc_path],
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        'resolve_mdformat_config_dir',
        lambda root: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_ensure_formatter_runtime',
        lambda **kwargs: None,
    )
    monkeypatch.setattr(
        check_markdown_format_idempotence,
        '_is_idempotent',
        lambda **kwargs: True,
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_markdown_format_idempotence._run(SimpleNamespace(paths=[Path('docs')]))  # noqa: SLF001

    assert exit_code == 0
    assert messages == ['Markdown format idempotence passed: checked 1 markdown file.']
