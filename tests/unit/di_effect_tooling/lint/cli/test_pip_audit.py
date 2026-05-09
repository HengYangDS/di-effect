"""Tests for the pip-audit package CLI runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.lint.cli.pip_audit as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_build_pip_audit_command_includes_repo_defaults(tmp_path: Path) -> None:
    command = module.build_pip_audit_command(
        'pip-audit',
        requirement_paths=[tmp_path / 'requirements.lock'],
        format_name='json',
        output_path=tmp_path / 'report.json',
        no_deps=True,
        service='osv',
        timeout=60,
        cache_dir=tmp_path / 'cache',
        progress_spinner='off',
    )

    assert command == [
        'pip-audit',
        '-r',
        str(tmp_path / 'requirements.lock'),
        '-f',
        'json',
        '-o',
        str(tmp_path / 'report.json'),
        '--no-deps',
        '-s',
        'osv',
        '--timeout',
        '60',
        '--cache-dir',
        str(tmp_path / 'cache'),
        '--progress-spinner',
        'off',
    ]


def test_should_skip_changed_only_for_non_dependency_changes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'resolve_diff_base', lambda root, base: 'origin/dev')  # noqa: ARG005
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base, head: ['docs/guide.md', 'packages/demo/src/app.py'],  # noqa: ARG005
    )

    assert module._should_skip_changed_only(  # noqa: SLF001
        tmp_path,
        TestNamespace(base='origin/dev', head='HEAD'),
    )


def test_should_not_skip_changed_only_for_dependency_changes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(module, 'resolve_diff_base', lambda root, base: 'origin/dev')  # noqa: ARG005
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base, head: ['packages/demo/pyproject.toml'],  # noqa: ARG005
    )

    assert not module._should_skip_changed_only(  # noqa: SLF001
        tmp_path,
        TestNamespace(base='origin/dev', head='HEAD'),
    )


def test_run_executes_canonical_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    requirement_path = tmp_path / 'requirements.lock'
    requirement_path.write_text('demo==1.0\n', encoding='utf-8')
    captured = {}
    emitted = capture_emit_lines(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: 'pip-audit')
    monkeypatch.setattr(module, 'ensure_output_file', lambda path: path)
    monkeypatch.setattr(module, 'ensure_output_dir', lambda path: path)
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, *, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 7
        ),
    )

    exit_code = module.run(
        TestNamespace(
            requirements=[requirement_path],
            output=tmp_path / 'report.json',
            format='json',
            no_deps=True,
            service='osv',
            timeout=60,
            cache_dir=tmp_path / 'cache',
            progress_spinner='off',
            changed_only=False,
            base=None,
            head=None,
        )
    )

    assert exit_code == 7
    assert captured == {
        'label': 'Running pip-audit',
        'command': [
            'pip-audit',
            '-r',
            str(requirement_path.resolve()),
            '-f',
            'json',
            '-o',
            str(tmp_path / 'report.json'),
            '--no-deps',
            '-s',
            'osv',
            '--timeout',
            '60',
            '--cache-dir',
            str(tmp_path / 'cache'),
            '--progress-spinner',
            'off',
        ],
        'cwd': tmp_path,
    }
    assert emitted == ['Output: report.json']


def test_run_skips_when_no_dependency_changes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    emitted = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_should_skip_changed_only', lambda root, args: True)

    exit_code = module.run(
        TestNamespace(
            requirements=None,
            output=tmp_path / 'report.json',
            format='json',
            no_deps=True,
            service=None,
            timeout=60,
            cache_dir=tmp_path / 'cache',
            progress_spinner=None,
            changed_only=True,
            base='origin/dev',
            head='HEAD',
        )
    )

    assert exit_code == 0
    assert emitted == ['No dependency changes detected; skipping pip-audit.']


def test_run_fails_when_requirement_file_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    emitted = capture_emit_lines(monkeypatch, module)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)

    exit_code = module.run(
        TestNamespace(
            requirements=[tmp_path / 'missing.lock'],
            output=tmp_path / 'report.json',
            format='json',
            no_deps=True,
            service=None,
            timeout=60,
            cache_dir=tmp_path / 'cache',
            progress_spinner=None,
            changed_only=False,
            base=None,
            head=None,
        )
    )

    assert exit_code == 1
    assert emitted == ['Requirements not found: missing.lock']
