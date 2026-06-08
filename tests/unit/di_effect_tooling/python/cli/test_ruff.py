"""Tests for the package-owned Ruff runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.runtime.frameworks.cyclopts as cyclopts_runtime
import di_effect_tooling.python.cli.ruff as run_ruff
from tests._factories import namespace_args
from tests._factories import path_args
from tests._tooling_output_capture import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


@pytest.fixture(autouse=True)
def _isolate_ci_output_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.delenv('GITLAB_CI', raising=False)


def test_run_returns_one_when_ruff_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: False)

    code = run_ruff.run(path_args(mode='check', check=False))

    assert code == 1


def test_run_rejects_unsupported_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(path_args(mode='fix', check=False))

    assert code == 2
    assert messages == ['Unsupported Ruff mode. Expected one of: check, format.']


def test_run_executes_ruff_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_warn_if_ruff_version_mismatch', lambda _root: None)
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 17
        ),
    )

    code = run_ruff.run(path_args('packages/demo.py', mode='check', check=False))

    assert code == 17
    assert captured == {
        'label': 'Running ruff check',
        'command': [
            '/usr/bin/python3',
            '-m',
            'ruff',
            'check',
            'packages/demo.py',
        ],
        'cwd': tmp_path,
    }


def test_run_executes_ruff_format_with_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_warn_if_ruff_version_mismatch', lambda _root: None)
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 19
        ),
    )

    code = run_ruff.run(path_args('packages/demo.py', mode='format', check=True))

    assert code == 19
    assert captured == {
        'label': 'Running ruff format',
        'command': [
            '/usr/bin/python3',
            '-m',
            'ruff',
            'format',
            '--check',
            'packages/demo.py',
        ],
        'cwd': tmp_path,
    }


def test_run_executes_ruff_check_with_ci_output_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_warn_if_ruff_version_mismatch', lambda _root: None)
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda label, command, cwd: (
            captured.update(
                {
                    'label': label,
                    'command': list(command),
                    'cwd': cwd,
                }
            )
            or 23
        ),
    )

    code = run_ruff.run(
        path_args(
            'packages/demo.py',
            mode='check',
            check=False,
            output_format='gitlab',
            output_file=Path('var/reports/ruff.gitlab.json'),
            ruff_config='.config/lint/python/ruff-strict.toml',
            ruff_config_override=['lint.ignore = []'],
            no_cache=True,
            force_exclude=True,
        )
    )

    assert code == 23
    assert captured == {
        'label': 'Running ruff check',
        'command': [
            '/usr/bin/python3',
            '-m',
            'ruff',
            'check',
            '--config',
            '.config/lint/python/ruff-strict.toml',
            '--config',
            'lint.ignore = []',
            '--no-cache',
            '--force-exclude',
            '--output-format',
            'gitlab',
            '--output-file',
            str(tmp_path / 'var/reports/ruff.gitlab.json'),
            'packages/demo.py',
        ],
        'cwd': tmp_path,
    }
    assert (tmp_path / 'var/reports').is_dir()


def test_run_executes_ruff_check_with_rule_selector_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_warn_if_ruff_version_mismatch', lambda _root: None)
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda _label, command, cwd: captured.update({'command': list(command), 'cwd': cwd}) or 0,
    )

    code = run_ruff.run(
        path_args(
            'packages/demo.py',
            mode='check',
            check=False,
            select=['F, E'],
            extend_select=['FBT001', 'slf001,perf401'],
            ignore=['D100'],
            exit_zero=True,
        )
    )

    assert code == 0
    assert captured['command'] == [
        '/usr/bin/python3',
        '-m',
        'ruff',
        'check',
        '--select',
        'F,E',
        '--extend-select',
        'FBT001,SLF001,PERF401',
        '--ignore',
        'D100',
        '--exit-zero',
        'packages/demo.py',
    ]


def test_run_executes_ruff_check_with_fix_options(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_warn_if_ruff_version_mismatch', lambda _root: None)
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda _label, command, cwd: captured.update({'command': list(command), 'cwd': cwd}) or 0,
    )

    code = run_ruff.run(
        path_args(
            'packages/demo.py',
            mode='check',
            check=False,
            select=['TC003'],
            fix=True,
            unsafe_fixes=True,
        )
    )

    assert code == 0
    assert captured['command'] == [
        '/usr/bin/python3',
        '-m',
        'ruff',
        'check',
        '--select',
        'TC003',
        '--fix',
        '--unsafe-fixes',
        'packages/demo.py',
    ]


def test_run_auto_selects_gitlab_output_format(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    monkeypatch.setenv('GITLAB_CI', 'true')
    monkeypatch.delenv('GITHUB_ACTIONS', raising=False)
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    monkeypatch.setattr(run_ruff, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_warn_if_ruff_version_mismatch', lambda _root: None)
    monkeypatch.setattr(
        run_ruff,
        'run_labeled_command',
        lambda _label, command, cwd: captured.update({'command': list(command), 'cwd': cwd}) or 0,
    )

    code = run_ruff.run(path_args('packages/demo.py', mode='check', check=False))

    assert code == 0
    assert captured['command'] == [
        '/usr/bin/python3',
        '-m',
        'ruff',
        'check',
        '--output-format',
        'gitlab',
        'packages/demo.py',
    ]


def test_run_rejects_invalid_output_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(path_args(mode='check', check=False, output_format='xml'))

    assert code == 2
    assert messages == [
        'Unsupported Ruff output format: xml. Expected one of: azure, concise, full, github, '
        'gitlab, grouped, json, json-lines, junit, pylint, rdjson, sarif.'
    ]


def test_run_rejects_explicit_format_output_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(path_args(mode='format', check=True, output_format='gitlab'))

    assert code == 2
    assert messages == [
        'Ruff --output-format is only supported by the repository wrapper for check mode.'
    ]


def test_run_rejects_explicit_format_output_file(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(
        path_args(mode='format', check=True, output_file=Path('var/reports/ruff.txt'))
    )

    assert code == 2
    assert messages == [
        'Ruff --output-file is only supported by the repository wrapper for check mode.'
    ]


def test_run_rejects_format_rule_selector_options(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(
        path_args(mode='format', check=True, extend_select=['FBT001'], ignore=['D'])
    )

    assert code == 2
    assert messages == [
        'Ruff rule selector options are only supported by the repository wrapper for check mode.'
    ]


def test_run_rejects_format_exit_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(path_args(mode='format', check=True, exit_zero=True))

    assert code == 2
    assert messages == [
        'Ruff --exit-zero is only supported by the repository wrapper for check mode.'
    ]


def test_run_rejects_format_fix_options(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ruff, 'require_module', lambda *_args, **_kwargs: True)
    messages = capture_emit_lines(monkeypatch, run_ruff)

    code = run_ruff.run(path_args(mode='format', check=True, fix=True, unsafe_fixes=True))

    assert code == 2
    assert messages == [
        'Ruff fix options are only supported by the repository wrapper for check mode.'
    ]


def test_warn_if_ruff_version_mismatch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_emit_lines(monkeypatch, run_ruff)
    monkeypatch.setattr(run_ruff.sys, 'executable', '/usr/bin/python3')
    monkeypatch.setattr(run_ruff, '_load_expected_ruff_version', lambda _root: '0.15.16')
    monkeypatch.setattr(run_ruff, '_installed_ruff_version', lambda: '0.15.0')

    run_ruff._warn_if_ruff_version_mismatch(tmp_path)  # noqa: SLF001

    assert messages == [
        'ADVISORY: Ruff interpreter /usr/bin/python3 reports 0.15.0; '
        'expected version 0.15.16 declared in pyproject.toml. '
        'Install/update the dev requirements environment.'
    ]


def test_warn_if_ruff_version_accepts_match(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_emit_lines(monkeypatch, run_ruff)
    monkeypatch.setattr(run_ruff, '_load_expected_ruff_version', lambda _root: '0.15.16')
    monkeypatch.setattr(run_ruff, '_installed_ruff_version', lambda: '0.15.16')

    run_ruff._warn_if_ruff_version_mismatch(tmp_path)  # noqa: SLF001

    assert messages == []


def test_run_command_expands_scoped_targets(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    merged_paths = [
        Path('packages/demo.py'),
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py'),
    ]

    monkeypatch.setattr(
        run_ruff,
        'run_cyclopts_prepared_command',
        lambda command_locals, **kwargs: (
            calls.update(
                {
                    'command_locals': dict(command_locals),
                    'kwargs': dict(kwargs),
                }
            )
            or 17
        ),
    )
    monkeypatch.setattr(
        run_ruff,
        'merge_scoped_target_paths',
        lambda _paths, *, targets_file: merged_paths,
    )

    code = run_ruff.run_command(
        'check',
        Path('packages/direct.py'),
        check=False,
        targets_file=Path('var/cache/policy/scoped_targets/ruff.txt'),
        config_path='config.toml',
        config_section='tools.run',
        log_json=True,
    )

    assert code == 17
    assert calls['command_locals']['mode'] == 'check'
    assert calls['command_locals']['targets_file'] == Path(
        'var/cache/policy/scoped_targets/ruff.txt'
    )
    prepared = calls['kwargs']['post_prepare'](
        namespace_args(
            mode='check',
            paths=[Path('packages/direct.py')],
            check=False,
            targets_file=Path('var/cache/policy/scoped_targets/ruff.txt'),
        )
    )
    assert prepared.paths == merged_paths
    assert calls['kwargs']['runner'] is run_ruff.run
    assert calls['kwargs']['ignore'] == ('mode', 'paths')


def test_main_delegates_to_cyclopts_app(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}

    def _fake_run(app: object, argv: object = None) -> int:
        calls['app'] = app
        calls['argv'] = argv
        return 9

    monkeypatch.setattr(cyclopts_runtime, 'run_cyclopts_app', _fake_run)

    assert run_ruff.main(['check']) == 9
    assert calls == {'app': run_ruff.app, 'argv': ['check']}
