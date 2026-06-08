"""Tests for the package-owned ty runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

import di_effect_tooling.python.cli.ty as run_ty
from tests._namespace import TestNamespace
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_on_unsupported_python(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 7, 17))
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    code = run_ty.run(TestNamespace(paths=[]))
    assert code == 0


def test_run_returns_one_when_ty_missing(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    target = tmp_path / 'packages' / 'demo.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('x = 1\n', encoding='utf-8')
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: None)
    code = run_ty.run(TestNamespace(paths=[Path('packages')]))
    assert code == 1


def test_run_skips_without_explicit_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: [])
    code = run_ty.run(TestNamespace(paths=[]))
    assert code == 0


def test_run_executes_ty_command(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(run_ty, '_warn_if_ty_version_mismatch', lambda **_kwargs: None)
    monkeypatch.setattr(run_ty, '_resolve_targets', lambda _root, _paths: ['packages/demo.py'])
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: 7)
    code = run_ty.run(TestNamespace(paths=[Path('packages')]))
    assert code == 7


def test_run_uses_default_targets_when_paths_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(
        run_ty,
        '_resolve_default_targets',
        lambda _root: ['packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py'],
    )
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(run_ty, '_warn_if_ty_version_mismatch', lambda **_kwargs: None)
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: [
            '/usr/bin/ty',
            'check',
            '--project',
            str(tmp_path),
            'packages/di-effect-tooling/src/di_effect_tooling/python/cli/ty.py',
        ],
    )
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: 0)
    code = run_ty.run(TestNamespace(paths=[]))
    assert code == 0


def test_run_fails_when_ty_reports_diagnostics(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(run_ty, '_warn_if_ty_version_mismatch', lambda **_kwargs: None)
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: 1)
    code = run_ty.run(TestNamespace(paths=[]))
    assert code == 1


def test_resolve_targets_keeps_directory_target(tmp_path: Path) -> None:
    pkg = tmp_path / 'packages'
    pkg.mkdir()
    first = pkg / 'first.py'
    second = pkg / 'second.pyi'
    ignored = pkg / 'notes.txt'
    first.write_text('print(1)\n', encoding='utf-8')
    second.write_text('x: int\n', encoding='utf-8')
    ignored.write_text('noop\n', encoding='utf-8')

    targets = run_ty._resolve_targets(tmp_path, [Path('packages')])  # noqa: SLF001
    assert targets == ['packages']


def test_resolve_targets_keeps_python_files_and_skips_non_python(tmp_path: Path) -> None:
    pkg = tmp_path / 'packages'
    pkg.mkdir()
    first = pkg / 'first.py'
    ignored = pkg / 'notes.txt'
    first.write_text('print(1)\n', encoding='utf-8')
    ignored.write_text('noop\n', encoding='utf-8')

    targets = run_ty._resolve_targets(
        tmp_path, [Path('packages/first.py'), Path('packages/notes.txt')]
    )  # noqa: SLF001
    assert targets == ['packages/first.py']


def test_build_command_includes_project_and_extra_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_ty, '_resolve_extra_search_paths', lambda _root: ['/tmp/a', '/tmp/b'])
    command = run_ty._build_command(  # noqa: SLF001
        executable='/usr/bin/ty',
        root=tmp_path,
        targets=['packages/demo.py'],
    )
    assert command == [
        '/usr/bin/ty',
        'check',
        '--project',
        str(tmp_path),
        '--output-format',
        'concise',
        '--extra-search-path',
        '/tmp/a',
        '--extra-search-path',
        '/tmp/b',
        'packages/demo.py',
    ]


def test_load_min_supported_python_reads_pyproject_setting(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_ty, 'load_python_config', lambda _root: {'ty': '3.8'})
    assert run_ty._load_min_supported_python(tmp_path) == (3, 8)  # noqa: SLF001


def test_resolve_extra_search_paths_deduplicates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    first = tmp_path / 'packages' / 'a' / 'src'
    second = tmp_path / 'packages' / 'b' / 'src'
    monkeypatch.setattr(run_ty, 'package_src_paths', lambda _root: [first, second, first])
    monkeypatch.setattr(run_ty, '_python_environment_search_paths', list)
    paths = run_ty._resolve_extra_search_paths(tmp_path)  # noqa: SLF001
    assert paths == [str(tmp_path.resolve()), str(first.resolve()), str(second.resolve())]


def test_probe_ty_version_parses_cli_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}

    def _fake_run(command: object, **kwargs: object) -> object:
        captured['command'] = list(command)
        captured['kwargs'] = dict(kwargs)
        return SimpleNamespace(returncode=0, stdout='ty 0.0.43 (abc123 2026-06-06)\n', stderr='')

    monkeypatch.setattr(run_ty, 'run_command', _fake_run)

    version = run_ty._probe_ty_version(  # noqa: SLF001
        executable='/usr/bin/ty',
        root=tmp_path,
        env={'PYTHONPATH': 'repo'},
    )

    assert version == '0.0.43'
    assert captured == {
        'command': ['/usr/bin/ty', '--version'],
        'kwargs': {
            'cwd': tmp_path,
            'env': {'PYTHONPATH': 'repo'},
            'check': False,
            'capture_output': True,
        },
    }


def test_warn_if_ty_version_mismatch(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_emit_lines(monkeypatch, run_ty)
    monkeypatch.setattr(run_ty, '_load_expected_ty_version', lambda _root: '0.0.43')
    monkeypatch.setattr(run_ty, '_probe_ty_version', lambda **_kwargs: '0.0.34')

    run_ty._warn_if_ty_version_mismatch(  # noqa: SLF001
        executable='/usr/bin/ty',
        root=tmp_path,
        env={'PYTHONPATH': 'repo'},
    )

    assert messages == [
        'ADVISORY: ty executable /usr/bin/ty reports 0.0.34; '
        'expected version 0.0.43 declared in pyproject.toml. '
        'Install/update the dev requirements environment.'
    ]


def test_warn_if_ty_version_accepts_match(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    messages = capture_emit_lines(monkeypatch, run_ty)
    monkeypatch.setattr(run_ty, '_load_expected_ty_version', lambda _root: '0.0.43')
    monkeypatch.setattr(run_ty, '_probe_ty_version', lambda **_kwargs: '0.0.43')

    run_ty._warn_if_ty_version_mismatch(  # noqa: SLF001
        executable='/usr/bin/ty',
        root=tmp_path,
        env={'PYTHONPATH': 'repo'},
    )

    assert messages == []


def test_should_batch_windows_targets_when_command_is_too_long(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(run_ty.sys, 'platform', 'win32')
    command = ['ty', 'check', *['x' * 3000, 'y' * 3000, 'z' * 3000]]
    assert run_ty._should_batch_windows_targets(command=command, target_count=3)  # noqa: SLF001


def test_batch_targets_for_windows_splits_by_command_length() -> None:
    prefix = ['ty', 'check', '--project', '/repo']
    targets = ['a' * 4000, 'b' * 4000, 'c' * 100]
    batches = run_ty._batch_targets_for_windows(command_prefix=prefix, targets=targets)  # noqa: SLF001
    assert len(batches) == 2
    assert batches[0] == ['a' * 4000]
    assert batches[1] == ['b' * 4000, 'c' * 100]


def test_run_ty_command_with_windows_batches_combines_results(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(run_ty.sys, 'platform', 'win32')
    monkeypatch.setattr(run_ty, 'WINDOWS_MAX_COMMAND_CHARS', 60)

    command_prefix = ['ty', 'check', '--project', '/repo', '--output-format', 'concise']
    targets = ['pkg/' + ('a' * 35), 'pkg/' + ('b' * 35)]
    command = list(command_prefix) + targets

    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **kwargs: list(command_prefix) + list(kwargs['targets']),
    )
    calls = []

    def _fake_run(command: object, *, root: object, env: object) -> int:  # noqa: ANN001
        calls.append(list(command))
        return 1 if len(calls) == 1 else 0

    monkeypatch.setattr(run_ty, '_run_ty_command', _fake_run)
    code = run_ty._run_ty_command_with_windows_batches(  # noqa: SLF001
        command=command,
        executable='ty',
        root=tmp_path,
        targets=targets,
        env={'PYTHONPATH': 'repo'},
    )

    assert len(calls) == 2
    assert code == 1
    assert [call[len(command_prefix) :][0] for call in calls] == targets


def test_run_ty_command_with_target_batches_groups_by_package(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []

    monkeypatch.setattr(
        run_ty,
        '_run_ty_command_with_windows_batches',
        lambda **kwargs: calls.append(list(kwargs['targets'])) or 0,
    )

    code = run_ty._run_ty_command_with_target_batches(  # noqa: SLF001
        executable='/usr/bin/ty',
        root=tmp_path,
        targets=[
            'packages/di-effect-cli/src/di_effect_cli/app.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
        env={},
    )

    assert code == 0
    assert calls == [
        ['packages/di-effect-cli/src/di_effect_cli/app.py'],
        [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
    ]
