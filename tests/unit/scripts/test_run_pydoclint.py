"""Tests for scripts.run.run_pydoclint."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.run import run_pydoclint

# ============================================================================
# Tests
# ============================================================================


def test_resolve_default_targets_uses_changed_package_python_files(monkeypatch, tmp_path):
    package_file = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    package_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_pydoclint,
        'git_changed_files',
        lambda _root, base, head: ['packages/demo/src/di_effect_demo/api.py', 'docs/guide.md'],
    )

    targets = run_pydoclint._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == ['packages/demo/src/di_effect_demo/api.py']


def test_resolve_default_targets_falls_back_to_packages_when_scope_empty(monkeypatch, tmp_path):
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_pydoclint,
        'git_changed_files',
        lambda _root, base, head: ['docs/guide.md'],
    )

    targets = run_pydoclint._resolve_default_targets(tmp_path)  # noqa: SLF001

    assert targets == ['packages']


def test_run_pydoclint_targets_batches_changed_files_by_package(monkeypatch, tmp_path):
    calls = []

    def _fake_run(label, command, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        return 0

    monkeypatch.setattr(run_pydoclint, 'run_labeled_command', _fake_run)

    code = run_pydoclint._run_pydoclint_targets(  # noqa: SLF001
        tmp_path,
        [
            'packages/di-effect-cli/src/di_effect_cli/app.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
        ],
    )

    assert code == 0
    assert calls == [
        (
            'Running pydoclint',
            [
                run_pydoclint.sys.executable,
                '-m',
                'pydoclint.main',
                '--config',
                'pyproject.toml',
                'packages/di-effect-cli/src/di_effect_cli/app.py',
            ],
            tmp_path,
        ),
        (
            'Running pydoclint',
            [
                run_pydoclint.sys.executable,
                '-m',
                'pydoclint.main',
                '--config',
                'pyproject.toml',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/defaults.py',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/more.py',
            ],
            tmp_path,
        ),
    ]


def test_main_skips_scoped_targets_on_cache_hit(monkeypatch, tmp_path):
    target = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'pydoclint': {'style': 'google'}}},
    )
    targets = ['packages/demo/src/di_effect_demo/api.py']
    messages = []

    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '1')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_pydoclint, 'require_module', lambda *args, **kwargs: True)
    monkeypatch.setattr(run_pydoclint, '_resolve_targets', lambda _args: list(targets))
    monkeypatch.setattr(
        run_pydoclint,
        'load_cache_entries',
        lambda *args, **kwargs: {
            run_pydoclint._cache_key(targets): {'fingerprint': 'abc'}  # noqa: SLF001
        },
    )
    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        run_pydoclint,
        'emit_check_skip',
        lambda label, *, reason: messages.append('{0} skipped: {1}.'.format(label, reason)),
    )
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('_run_pydoclint_batches should not run on cache hit')
        ),
    )

    code = run_pydoclint.main()

    assert code == 0
    assert messages == ['Pydoclint skipped: cache hit.']


def test_main_only_caches_success_for_scoped_targets(monkeypatch, tmp_path):
    target = tmp_path / 'packages' / 'demo' / 'src' / 'di_effect_demo' / 'api.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('VALUE = 1\n', encoding='utf-8')
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'pydoclint': {'style': 'google'}}},
    )
    targets = ['packages/demo/src/di_effect_demo/api.py']
    saved = []

    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '1')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_pydoclint, 'require_module', lambda *args, **kwargs: True)
    monkeypatch.setattr(run_pydoclint, '_resolve_targets', lambda _args: list(targets))
    monkeypatch.setattr(run_pydoclint, 'load_cache_entries', lambda *args, **kwargs: {})
    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', lambda *args, **kwargs: 'abc')
    monkeypatch.setattr(
        run_pydoclint,
        'save_cache_entries',
        lambda **kwargs: saved.append(kwargs),
    )
    monkeypatch.setattr(run_pydoclint, '_run_pydoclint_batches', lambda *args, **kwargs: 1)

    code = run_pydoclint.main()

    assert code == 1
    assert saved == []

    monkeypatch.setattr(run_pydoclint, '_run_pydoclint_batches', lambda *args, **kwargs: 0)

    code = run_pydoclint.main()

    assert code == 0
    assert len(saved) == 1
    assert saved[0]['entries'][run_pydoclint._cache_key(targets)] == {  # noqa: SLF001
        'fingerprint': 'abc'
    }


def test_main_does_not_enable_cache_for_directory_targets(monkeypatch, tmp_path):
    (tmp_path / 'packages').mkdir(parents=True, exist_ok=True)
    calls = []

    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '1')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_pydoclint, 'require_module', lambda *args, **kwargs: True)
    monkeypatch.setattr(run_pydoclint, '_resolve_targets', lambda _args: ['packages'])
    monkeypatch.setattr(
        run_pydoclint,
        'load_cache_entries',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('directory targets should not load cache')
        ),
    )
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda _root, batches: calls.append([list(batch) for batch in batches]) or 0,
    )

    code = run_pydoclint.main()

    assert code == 0
    assert calls == [[['packages']]]


def test_main_runs_only_uncached_batches(monkeypatch, tmp_path):
    package_target = 'packages/demo/src/di_effect_demo/api.py'
    script_target = 'scripts/checks/check_demo.py'
    package_file = tmp_path / package_target
    script_file = tmp_path / script_target
    saved = []
    executed = []

    package_file.parent.mkdir(parents=True, exist_ok=True)
    script_file.parent.mkdir(parents=True, exist_ok=True)
    package_file.write_text('VALUE = 1\n', encoding='utf-8')
    script_file.write_text('VALUE = 2\n', encoding='utf-8')
    write_toml_mapping(
        tmp_path / 'pyproject.toml',
        {'tool': {'pydoclint': {'style': 'google'}}},
    )

    monkeypatch.setenv(run_pydoclint.CACHE_ENV, '1')
    monkeypatch.setattr(run_pydoclint, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_pydoclint, 'require_module', lambda *args, **kwargs: True)
    monkeypatch.setattr(
        run_pydoclint,
        '_resolve_targets',
        lambda _args: [package_target, script_target],
    )
    monkeypatch.setattr(
        run_pydoclint,
        'load_cache_entries',
        lambda *args, **kwargs: {
            run_pydoclint._cache_key([package_target]): {'fingerprint': 'pkg-fingerprint'}  # noqa: SLF001
        },
    )

    def _fake_fingerprint(_root, targets):  # noqa: ANN001
        if list(targets) == [package_target, script_target]:
            return 'full-fingerprint'
        if list(targets) == [package_target]:
            return 'pkg-fingerprint'
        if list(targets) == [script_target]:
            return 'script-fingerprint'
        message = 'unexpected targets: {0}'.format(targets)
        raise AssertionError(message)

    monkeypatch.setattr(run_pydoclint, '_compute_fingerprint', _fake_fingerprint)
    monkeypatch.setattr(
        run_pydoclint,
        'save_cache_entries',
        lambda **kwargs: saved.append(kwargs),
    )
    monkeypatch.setattr(
        run_pydoclint,
        '_run_pydoclint_batches',
        lambda _root, batches: executed.append([list(batch) for batch in batches]) or 0,
    )

    code = run_pydoclint.main()

    assert code == 0
    assert executed == [[[script_target]]]
    assert len(saved) == 1
    assert saved[0]['entries'][run_pydoclint._cache_key([package_target])] == {  # noqa: SLF001
        'fingerprint': 'pkg-fingerprint'
    }
    assert saved[0]['entries'][run_pydoclint._cache_key([script_target])] == {  # noqa: SLF001
        'fingerprint': 'script-fingerprint'
    }
