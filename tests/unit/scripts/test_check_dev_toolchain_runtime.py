"""Tests for scripts.checks.check_dev_toolchain_runtime."""

# ============================================================================
# Imports
# ============================================================================

import sys
from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_dev_toolchain_runtime as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_modules_and_mdformat_runtime(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(module, '_module_available', lambda name: name == 'pytest')  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_check_mdformat_runtime',
        lambda _root: 'mdformat runtime unavailable: broken',
    )  # noqa: SLF001

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == [
        'missing module for build: build',
        'missing module for ruff: ruff',
        'missing module for mypy: mypy',
        'missing module for pre_commit: pre_commit',
        'mdformat runtime unavailable: broken',
    ]


def test_build_repair_command_uses_lockfile_for_active_interpreter(tmp_path: Path):
    lock_path = tmp_path / '.config' / 'requirements' / 'requirements-dev.lock'
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text('pytest==9.0.2\n', encoding='utf-8')

    command = list(module._build_repair_command(tmp_path))  # noqa: SLF001

    assert command == [
        sys.executable,
        '-m',
        'pip',
        'install',
        '-r',
        '.config/requirements/requirements-dev.lock',
    ]


def test_build_repair_command_falls_back_to_txt_when_lockfile_is_missing(tmp_path: Path):
    txt_path = tmp_path / '.config' / 'requirements' / 'requirements-dev.txt'
    txt_path.parent.mkdir(parents=True, exist_ok=True)
    txt_path.write_text('pytest==9.0.2\n', encoding='utf-8')

    command = list(module._build_repair_command(tmp_path))  # noqa: SLF001

    assert command == [
        sys.executable,
        '-m',
        'pip',
        'install',
        '-r',
        '.config/requirements/requirements-dev.txt',
    ]


def test_main_emits_failure_report_when_toolchain_is_incomplete(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['missing module for mdformat: mdformat'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main([])

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Dev toolchain runtime',
        rows=[
            ('Python', sys.version.split()[0]),
            ('Interpreter', sys.executable),
            ('Broken entries', 1),
        ],
        issues=['missing module for mdformat: mdformat'],
        hint=(
            'run "python -m scripts.checks.check_dev_toolchain_runtime --repair" '
            'inside the active environment, or recreate the environment from '
            'the canonical requirements lock'
        ),
        issue_title='Broken entries',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Dev toolchain runtime'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_repairs_and_emits_success(monkeypatch, tmp_path: Path):
    messages = []
    issues = iter([['missing module for ruff: ruff'], []])

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: next(issues))  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_build_repair_command',
        lambda _root: [
            sys.executable,
            '-m',
            'pip',
            'install',
            '-r',
            '.config/requirements/requirements-dev.txt',
        ],
    )  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(returncode=0, stdout='', stderr=''),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main(['--repair'])

    assert exit_code == 0
    assert messages == [
        'Dev toolchain runtime notice: repairing active interpreter toolchain.',
        'Dev toolchain runtime passed: active interpreter repaired.',
    ]
