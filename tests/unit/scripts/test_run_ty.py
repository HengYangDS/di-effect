"""Tests for scripts.run.run_ty."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_ty

# ============================================================================
# Tests
# ============================================================================


def test_run_skips_on_unsupported_python(monkeypatch):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 7, 17))
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    code = run_ty._run(SimpleNamespace(paths=[]))  # noqa: SLF001
    assert code == 0


def test_run_returns_one_when_ty_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    target = tmp_path / 'packages' / 'demo.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('x = 1\n', encoding='utf-8')
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: None)
    code = run_ty._run(SimpleNamespace(paths=[Path('packages')]))  # noqa: SLF001
    assert code == 1


def test_run_skips_without_explicit_targets(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: [])
    code = run_ty._run(SimpleNamespace(paths=[]))  # noqa: SLF001
    assert code == 0


def test_run_executes_ty_command(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(run_ty, '_resolve_targets', lambda _root, _paths: ['packages/demo.py'])
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: (7, []))
    code = run_ty._run(SimpleNamespace(paths=[Path('packages')], fail_on_new=False))  # noqa: SLF001
    assert code == 7


def test_run_uses_default_targets_when_paths_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: ['scripts/run/run_ty.py'])
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: [
            '/usr/bin/ty',
            'check',
            '--project',
            str(tmp_path),
            'scripts/run/run_ty.py',
        ],
    )
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: (0, []))
    code = run_ty._run(SimpleNamespace(paths=[]))  # noqa: SLF001
    assert code == 0


def test_run_passes_when_ty_diagnostics_match_baseline(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    diagnostics = [
        {
            'path': 'packages/demo.py',
            'line': 1,
            'column': 1,
            'severity': 'error',
            'rule': 'unknown-argument',
            'message': 'sample',
        }
    ]
    baseline_path = tmp_path / 'rules' / 'lint' / 'baselines' / 'ty-baseline.json'
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text('{}\n', encoding='utf-8')
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: (1, diagnostics))
    monkeypatch.setattr(
        run_ty,
        '_load_baseline',
        lambda _path: {('packages/demo.py', 1, 1, 'error', 'unknown-argument')},
    )
    code = run_ty._run(SimpleNamespace(paths=[], baseline=baseline_path.as_posix()))  # noqa: SLF001
    assert code == 0


def test_run_fails_when_ty_diagnostics_are_new(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    diagnostics = [
        {
            'path': 'packages/demo.py',
            'line': 1,
            'column': 1,
            'severity': 'error',
            'rule': 'unknown-argument',
            'message': 'sample',
        }
    ]
    baseline_path = tmp_path / 'rules' / 'lint' / 'baselines' / 'ty-baseline.json'
    baseline_path.parent.mkdir(parents=True, exist_ok=True)
    baseline_path.write_text('{}\n', encoding='utf-8')
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: (1, diagnostics))
    monkeypatch.setattr(run_ty, '_load_baseline', lambda _path: set())
    code = run_ty._run(SimpleNamespace(paths=[], baseline=baseline_path.as_posix()))  # noqa: SLF001
    assert code == 1


def test_run_treats_missing_default_baseline_as_zero_debt(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    diagnostics = [
        {
            'path': 'packages/demo.py',
            'line': 1,
            'column': 1,
            'severity': 'error',
            'rule': 'unknown-argument',
            'message': 'sample',
        }
    ]
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: (1, diagnostics))
    monkeypatch.setattr(
        run_ty,
        '_load_baseline',
        lambda _path: (_ for _ in ()).throw(
            AssertionError('should not load missing default baseline')
        ),
    )

    code = run_ty._run(SimpleNamespace(paths=[]))  # noqa: SLF001

    assert code == 1


def test_run_fails_when_custom_baseline_is_missing(monkeypatch, tmp_path):
    lines = []
    monkeypatch.setattr(run_ty.sys, 'version_info', (3, 12, 0))
    monkeypatch.setattr(run_ty, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_ty, '_load_min_supported_python', lambda _root: (3, 8))
    monkeypatch.setattr(run_ty, '_resolve_default_targets', lambda _root: ['packages/demo.py'])
    monkeypatch.setattr(run_ty, 'require_executable', lambda *_args, **_kwargs: '/usr/bin/ty')
    monkeypatch.setattr(run_ty, 'apply_pythonpath', lambda: {'PYTHONPATH': 'repo'})
    monkeypatch.setattr(
        run_ty,
        '_build_command',
        lambda **_kwargs: ['/usr/bin/ty', 'check', '--project', str(tmp_path), 'packages/demo.py'],
    )
    monkeypatch.setattr(run_ty, '_run_ty_command', lambda *_args, **_kwargs: (1, []))
    monkeypatch.setattr(run_ty, 'emit_line', lambda message, **_kwargs: lines.append(message))

    code = run_ty._run(SimpleNamespace(paths=[], baseline='var/custom/ty-baseline.json'))  # noqa: SLF001

    assert code == 1
    assert any('Ty baseline' in line and 'not found' in line for line in lines)


def test_write_baseline_uses_canonical_json_escaping(tmp_path):
    baseline_path = tmp_path / 'rules' / 'lint' / 'baselines' / 'ty-baseline.json'

    run_ty._write_baseline(  # noqa: SLF001
        baseline_path,
        [
            {
                'path': 'packages/demo.py',
                'line': 1,
                'column': 2,
                'severity': 'error',
                'rule': 'demo',
                'message': 'message — detail',
            }
        ],
    )

    payload = baseline_path.read_text(encoding='utf-8')

    assert '\\u2014' in payload
    assert '—' not in payload


def test_resolve_targets_keeps_directory_target(tmp_path):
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


def test_resolve_targets_keeps_python_files_and_skips_non_python(tmp_path):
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


def test_build_command_includes_project_and_extra_paths(monkeypatch, tmp_path):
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


def test_load_min_supported_python_reads_pyproject_setting(monkeypatch, tmp_path):
    monkeypatch.setattr(run_ty, 'load_python_config', lambda _root: {'ty': '3.8'})
    assert run_ty._load_min_supported_python(tmp_path) == (3, 8)  # noqa: SLF001


def test_parse_python_version_accepts_major_minor():
    assert run_ty._parse_python_version('3.12') == (3, 12)  # noqa: SLF001


def test_resolve_extra_search_paths_deduplicates(monkeypatch, tmp_path):
    first = tmp_path / 'packages' / 'a' / 'src'
    second = tmp_path / 'packages' / 'b' / 'src'
    monkeypatch.setattr(run_ty, 'package_src_paths', lambda _root: [first, second, first])
    paths = run_ty._resolve_extra_search_paths(tmp_path)  # noqa: SLF001
    assert paths == [str(first.resolve()), str(second.resolve())]


def test_should_batch_windows_targets_when_command_is_too_long(monkeypatch):
    monkeypatch.setattr(run_ty.sys, 'platform', 'win32')
    command = ['ty', 'check', *['x' * 3000, 'y' * 3000, 'z' * 3000]]
    assert run_ty._should_batch_windows_targets(command=command, target_count=3)  # noqa: SLF001


def test_batch_targets_for_windows_splits_by_command_length():
    prefix = ['ty', 'check', '--project', '/repo']
    targets = ['a' * 4000, 'b' * 4000, 'c' * 100]
    batches = run_ty._batch_targets_for_windows(command_prefix=prefix, targets=targets)  # noqa: SLF001
    assert len(batches) == 2
    assert batches[0] == ['a' * 4000]
    assert batches[1] == ['b' * 4000, 'c' * 100]


def test_run_ty_command_with_windows_batches_combines_results(monkeypatch, tmp_path):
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

    def _fake_run(command, *, root, env):  # noqa: ANN001
        calls.append(list(command))
        batch_targets = command[len(command_prefix) :]
        diag = {
            'path': batch_targets[0],
            'line': 1,
            'column': 1,
            'severity': 'error',
            'rule': 'unknown-argument',
            'message': 'demo',
        }
        return (1 if len(calls) == 1 else 0, [diag])

    monkeypatch.setattr(run_ty, '_run_ty_command', _fake_run)
    code, diagnostics = run_ty._run_ty_command_with_windows_batches(  # noqa: SLF001
        command=command,
        executable='ty',
        root=tmp_path,
        targets=targets,
        env={'PYTHONPATH': 'repo'},
    )

    assert len(calls) == 2
    assert code == 1
    assert [item['path'] for item in diagnostics] == targets


def test_run_ty_command_with_target_batches_groups_by_package(monkeypatch, tmp_path):
    calls = []

    monkeypatch.setattr(
        run_ty,
        '_run_ty_command_with_windows_batches',
        lambda **kwargs: calls.append(list(kwargs['targets'])) or (0, []),
    )

    code, diagnostics = run_ty._run_ty_command_with_target_batches(  # noqa: SLF001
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
    assert diagnostics == []
    assert calls == [
        ['packages/di-effect-cli/src/di_effect_cli/app.py'],
        [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
    ]


def test_parse_concise_diagnostics_supports_current_ty_output():
    output = (
        'warning[redundant-cast] packages\\\\demo.py:3:14: Value is already of type `object`\n'
        'error[unknown-argument] packages\\\\other.py:9:2: Argument `x` does not match any known parameter\n'
    )

    diagnostics = run_ty._parse_concise_diagnostics(output)  # noqa: SLF001

    assert diagnostics == [
        {
            'path': 'packages/demo.py',
            'line': 3,
            'column': 14,
            'severity': 'warning',
            'rule': 'redundant-cast',
            'message': 'Value is already of type `object`',
        },
        {
            'path': 'packages/other.py',
            'line': 9,
            'column': 2,
            'severity': 'error',
            'rule': 'unknown-argument',
            'message': 'Argument `x` does not match any known parameter',
        },
    ]


def test_parse_concise_diagnostics_supports_legacy_ty_output():
    output = 'packages/demo.py:3:14: warning[redundant-cast] Value is already of type `object`\n'

    diagnostics = run_ty._parse_concise_diagnostics(output)  # noqa: SLF001

    assert diagnostics == [
        {
            'path': 'packages/demo.py',
            'line': 3,
            'column': 14,
            'severity': 'warning',
            'rule': 'redundant-cast',
            'message': 'Value is already of type `object`',
        }
    ]
