"""Tests for scripts.run.run_mypy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_mypy

# ============================================================================
# Tests
# ============================================================================


def test_typed_ast_fallback_target_upgrades_legacy_versions():
    assert run_mypy._typed_ast_fallback_target((3, 6)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 7)) == (3, 8)  # noqa: SLF001
    assert run_mypy._typed_ast_fallback_target((3, 8)) == (3, 8)  # noqa: SLF001


def test_run_mypy_includes_python_version_flag(monkeypatch, tmp_path: Path):
    captured = {}

    def _fake_run(command, cwd=None, env=None):  # noqa: ANN001
        captured['command'] = list(command)
        captured['cwd'] = cwd
        captured['env'] = dict(env or {})

        class _Result:
            returncode = 0

        return _Result()

    monkeypatch.setattr(run_mypy, 'run_command', _fake_run)
    code = run_mypy._run_mypy(  # noqa: SLF001
        tmp_path,
        {'PYTHONPATH': '/workspace'},
        Path('/usr/local/bin/python'),
        ['packages/demo.py'],
        use_daemon=False,
        python_version=(3, 8),
    )
    assert code == 0
    assert captured['command'] == [
        '/usr/local/bin/python',
        '-m',
        'mypy',
        '--python-version',
        '3.8',
        'packages/demo.py',
    ]


def test_resolve_default_targets_uses_changed_package_python_files(monkeypatch, tmp_path: Path):
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(
        run_mypy,
        'git_changed_files',
        lambda _root, base, head: ['packages/demo/src/di_effect_demo/api.py', 'docs/guide.md'],
    )

    targets = run_mypy._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == ['packages/demo/src/di_effect_demo/api.py']


def test_run_mypy_targets_batches_changed_files_by_package(monkeypatch, tmp_path: Path):
    calls = []

    def _fake_run(
        _root,
        _env,
        _python_exe,
        targets,
        *,
        use_daemon,
        python_version,  # noqa: ANN001
    ):
        calls.append((list(targets), use_daemon, python_version))
        return 0

    monkeypatch.setattr(run_mypy, '_run_mypy', _fake_run)

    code = run_mypy._run_mypy_targets(  # noqa: SLF001
        tmp_path,
        {},
        Path('/usr/bin/python'),
        [
            'packages/di-effect-cli/src/di_effect_cli/app.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
        use_daemon=False,
        python_version=(3, 8),
    )

    assert code == 0
    assert calls == [
        (
            ['packages/di-effect-cli/src/di_effect_cli/app.py'],
            False,
            (3, 8),
        ),
        (
            [
                'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
            ],
            False,
            (3, 8),
        ),
    ]
