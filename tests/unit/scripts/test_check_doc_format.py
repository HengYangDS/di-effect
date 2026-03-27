"""Tests for scripts.checks.check_doc_format."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.checks import check_doc_format as module

# ============================================================================
# Tests
# ============================================================================


def test_run_treats_missing_default_baseline_as_empty_set(monkeypatch, tmp_path: Path):
    lines = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_print_header', lambda: None)
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda *_args, **_kwargs: ['guide.md:2 - Missing space after # in heading'],
    )
    monkeypatch.setattr(module, 'emit_line', lines.append)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            baseline='docs/.format_baseline.txt',
            baseline_is_default=True,
            update_baseline=False,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
        )
    )

    assert code == 1
    assert not any('not found' in line for line in lines)
    assert any('Found 1 formatting issues in 1 files:' in line for line in lines)


def test_run_fails_when_custom_baseline_is_missing(monkeypatch, tmp_path: Path):
    lines = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_print_header', lambda: None)
    monkeypatch.setattr(module, '_collect_issues', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, 'emit_line', lines.append)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            baseline='var/custom/doc-format-baseline.txt',
            baseline_is_default=False,
            update_baseline=False,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
        )
    )

    assert code == 1
    assert lines == ['Doc format baseline var/custom/doc-format-baseline.txt not found.']


def test_update_baseline_requires_path(monkeypatch, tmp_path: Path):
    lines = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_print_header', lambda: None)
    monkeypatch.setattr(module, '_collect_issues', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(module, 'emit_line', lines.append)

    code = module._run(  # noqa: SLF001
        SimpleNamespace(
            baseline=None,
            baseline_is_default=True,
            update_baseline=True,
            no_baseline=False,
            warn_only=False,
            jobs=0,
            paths=[],
        )
    )

    assert code == 2
    assert lines == ['ERROR: --update-baseline requires a baseline path.']


def test_run_marks_config_baseline_as_non_default(monkeypatch):
    captured = {}
    monkeypatch.setattr(module, 'apply_cli_options', lambda *_args, **_kwargs: {'baseline': 'file'})
    monkeypatch.setattr(
        module,
        '_run',
        lambda args: captured.update({'args': args}) or 0,
    )

    exit_code = module.run(
        ctx=None,
        baseline=None,
        update_baseline=False,
        no_baseline=False,
        warn_only=False,
        jobs=0,
        config_path=None,
        config_section=None,
        log_json=False,
        paths=[],
    )

    assert exit_code == 0
    assert captured['args'].baseline_is_default is False
