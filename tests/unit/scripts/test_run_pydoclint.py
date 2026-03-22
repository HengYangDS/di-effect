"""Tests for scripts.run.run_pydoclint."""

# ============================================================================
# Imports
# ============================================================================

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
