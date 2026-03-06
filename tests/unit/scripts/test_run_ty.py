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


def test_resolve_targets_expands_python_sources(tmp_path):
    pkg = tmp_path / 'packages'
    pkg.mkdir()
    first = pkg / 'first.py'
    second = pkg / 'second.pyi'
    ignored = pkg / 'notes.txt'
    first.write_text('print(1)\n', encoding='utf-8')
    second.write_text('x: int\n', encoding='utf-8')
    ignored.write_text('noop\n', encoding='utf-8')

    targets = run_ty._resolve_targets(tmp_path, [Path('packages')])  # noqa: SLF001
    assert targets == ['packages/first.py', 'packages/second.pyi']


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
