"""Tests for scripts.run.run_changed_tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import CLIError
from scripts.run import run_changed_tests

# ============================================================================
# Helpers
# ============================================================================


class _FakeEvidence:
    def __init__(self):
        self.evidence_dir = None
        self.messages = []
        self.latest_records = []
        self.closed = None

    def emit(self, message: str) -> None:
        self.messages.append(message)

    def record_latest(self, key: str, extra):  # noqa: ANN001
        self.latest_records.append((key, extra))

    def close(self, status: str, exit_code: int) -> None:
        self.closed = (status, exit_code)


def _build_args(fallback: str) -> SimpleNamespace:
    return SimpleNamespace(
        base='origin/main',
        head='HEAD',
        working_tree_scope=False,
        changed_files_manifest=None,
        fallback=fallback,
        include_integration=False,
        include_e2e=False,
        print_only=False,
        pytest_args=None,
    )


def _write_file(path: Path, content: str = 'pass\n') -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


def _write_package_pyproject(root: Path, directory_name: str, package_name: str) -> Path:
    """Write one minimal package pyproject for changed-test selection."""
    return _write_file(
        root / 'packages' / directory_name / 'pyproject.toml',
        '[project]\nname = "{0}"\nversion = "0.1.0"\n'.format(package_name),
    )


# ============================================================================
# Tests
# ============================================================================


def test_run_skips_execution_when_no_impacted_tests_and_fallback_none(monkeypatch, tmp_path):
    evidence = _FakeEvidence()
    args = _build_args('none')

    monkeypatch.setattr(run_changed_tests.EvidenceSession, 'from_args', lambda **_kwargs: evidence)
    monkeypatch.setattr(run_changed_tests, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_changed_tests, '_resolve_base', lambda *_args, **_kwargs: 'origin/main')
    monkeypatch.setattr(run_changed_tests, '_load_impact_map', list)
    monkeypatch.setattr(run_changed_tests, 'git_diff_files', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(
        run_changed_tests,
        'append_run_tests_args',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('append_run_tests_args must not be called'),
        ),
    )
    monkeypatch.setattr(
        run_changed_tests,
        'run_labeled_command',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('run_labeled_command must not be called'),
        ),
    )

    code = run_changed_tests._run(args, [])  # noqa: SLF001

    assert code == 0
    assert evidence.messages == ['No impacted tests selected; skipping test run.']
    assert evidence.latest_records == [
        (
            'changed_tests',
            {'status': 'success', 'exit_code': 0, 'base': 'origin/main', 'head': 'HEAD'},
        ),
    ]
    assert evidence.closed == ('success', 0)


def test_run_uses_working_tree_scope_when_enabled(monkeypatch, tmp_path):
    evidence = _FakeEvidence()
    args = _build_args('none')
    args.working_tree_scope = True
    captured = {'command': None}

    monkeypatch.setattr(run_changed_tests.EvidenceSession, 'from_args', lambda **_kwargs: evidence)
    monkeypatch.setattr(run_changed_tests, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_changed_tests,
        '_resolve_base',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_resolve_base must not be called for working tree scope')
        ),
    )
    monkeypatch.setattr(
        run_changed_tests,
        'git_diff_files',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('git_diff_files must not be called for working tree scope')
        ),
    )
    monkeypatch.setattr(run_changed_tests, '_load_impact_map', list)
    monkeypatch.setattr(run_changed_tests, 'git_changed_files', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(run_changed_tests, 'apply_pythonpath', lambda **_kwargs: {})
    monkeypatch.setattr(run_changed_tests, 'make_evidence_execute', lambda _evidence: None)
    monkeypatch.setattr(
        run_changed_tests,
        'append_run_tests_args',
        lambda run_args, _args, pytest_args: run_args.extend(['--pytest-args', *pytest_args]),
    )

    def _fake_run_labeled_command(_label, command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return 0

    monkeypatch.setattr(run_changed_tests, 'run_labeled_command', _fake_run_labeled_command)

    code = run_changed_tests._run(args, [])  # noqa: SLF001

    assert code == 0
    assert captured['command'] is None
    assert evidence.latest_records == [
        (
            'changed_tests',
            {'status': 'success', 'exit_code': 0, 'base': 'WORKTREE', 'head': 'WORKTREE'},
        ),
    ]


def test_run_uses_manifest_scope_when_provided(monkeypatch, tmp_path):
    evidence = _FakeEvidence()
    args = _build_args('none')
    args.working_tree_scope = True
    args.changed_files_manifest = 'var/artifacts/autonomy/verifier_changed_files_manifest.txt'
    captured = {'pytest_args': None}

    _write_package_pyproject(tmp_path, 'di-effect-tooling', 'di-effect-tooling')
    (tmp_path / 'tests' / 'unit' / 'di_effect_tooling').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'var' / 'artifacts' / 'autonomy').mkdir(parents=True, exist_ok=True)
    (
        tmp_path / 'var' / 'artifacts' / 'autonomy' / 'verifier_changed_files_manifest.txt'
    ).write_text(
        'packages/di-effect-tooling/src/tooling.py\\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(run_changed_tests.EvidenceSession, 'from_args', lambda **_kwargs: evidence)
    monkeypatch.setattr(run_changed_tests, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        run_changed_tests,
        '_resolve_base',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('_resolve_base must not be called for manifest scope')
        ),
    )
    monkeypatch.setattr(
        run_changed_tests,
        'git_diff_files',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('git_diff_files must not be called for manifest scope')
        ),
    )
    monkeypatch.setattr(
        run_changed_tests,
        'git_changed_files',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('git_changed_files must not be called for manifest scope')
        ),
    )
    monkeypatch.setattr(run_changed_tests, '_load_impact_map', list)
    monkeypatch.setattr(run_changed_tests, 'apply_pythonpath', lambda **_kwargs: {})
    monkeypatch.setattr(run_changed_tests, 'make_evidence_execute', lambda _evidence: None)

    def _fake_append_run_tests_args(run_args, _args, pytest_args):  # noqa: ANN001
        captured['pytest_args'] = list(pytest_args)
        run_args.extend(['--pytest-args', *pytest_args])

    monkeypatch.setattr(run_changed_tests, 'append_run_tests_args', _fake_append_run_tests_args)
    monkeypatch.setattr(run_changed_tests, 'run_labeled_command', lambda *_args, **_kwargs: 0)
    run_changed_tests._package_test_records.cache_clear()  # noqa: SLF001

    code = run_changed_tests._run(args, [])  # noqa: SLF001

    assert code == 0
    assert captured['pytest_args'] == [str(tmp_path / 'tests' / 'unit' / 'di_effect_tooling')]
    assert evidence.latest_records == [
        (
            'changed_tests',
            {'status': 'success', 'exit_code': 0, 'base': 'MANIFEST', 'head': 'MANIFEST'},
        ),
    ]


def test_load_changed_files_manifest_rejects_utf8_bom(tmp_path: Path):
    manifest = tmp_path / 'changed_files_manifest.txt'
    manifest.write_bytes(
        b'\xef\xbb\xbf'
        b'packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity_defaults.py\n'
    )

    with pytest.raises(UnicodeDecodeError, match='UTF-8 BOM'):
        run_changed_tests._load_changed_files_manifest(  # noqa: SLF001
            tmp_path,
            'changed_files_manifest.txt',
        )


def test_build_test_env_strips_manifest_and_sets_property_flag(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        run_changed_tests,
        'apply_pythonpath',
        lambda **_kwargs: {
            'BASE_ENV': '1',
            'DI_EFFECT_CHANGED_FILES_MANIFEST': 'var/tools/autonomous/cache/pre-push.txt',
            'DI_EFFECT_PRE_PUSH_STRICT': '1',
        },
    )

    env = run_changed_tests._build_test_env(  # noqa: SLF001
        root=tmp_path,
        selected=[tmp_path / 'tests' / 'property' / 'di_effect_tooling'],
    )

    assert env == {
        'BASE_ENV': '1',
        'DI_EFFECT_PROPERTY_TESTS': '1',
    }


def test_collect_package_test_files_resolves_directory_alias_to_canonical_module(
    tmp_path: Path,
) -> None:
    package_dir = tmp_path / 'packages' / 'compat-local'
    _write_package_pyproject(tmp_path, 'compat-local', 'di-effect-compat')
    _write_file(package_dir / 'src' / 'di_effect_compat' / 'api.py')
    expected = _write_file(tmp_path / 'tests' / 'unit' / 'di_effect_compat' / 'test_api.py')
    run_changed_tests._package_test_records.cache_clear()  # noqa: SLF001

    selected = run_changed_tests._collect_package_test_files(  # noqa: SLF001
        tmp_path,
        'packages/compat-local/src/di_effect_compat/api.py',
    )

    assert selected == [expected]


def test_collect_fallback_targets_maps_directory_alias_to_canonical_test_root(
    tmp_path: Path,
) -> None:
    _write_package_pyproject(tmp_path, 'compat-local', 'di-effect-compat')
    expected = tmp_path / 'tests' / 'unit' / 'di_effect_compat'
    expected.mkdir(parents=True, exist_ok=True)
    run_changed_tests._package_test_records.cache_clear()  # noqa: SLF001

    selected = run_changed_tests._collect_fallback_targets(  # noqa: SLF001
        tmp_path,
        'packages/compat-local/README.md',
    )

    assert selected == [expected]


def test_package_test_records_raise_cli_error_when_package_metadata_load_fails(
    monkeypatch,
    tmp_path: Path,
) -> None:
    run_changed_tests._package_test_records.cache_clear()  # noqa: SLF001
    monkeypatch.setattr(
        run_changed_tests,
        'collect_package_records_or_raise_cli_error',
        lambda *, root, message_prefix=None, hint=None: (_ for _ in ()).throw(  # noqa: ARG005,SLF001
            CLIError(
                'changed test package metadata load failed: invalid package metadata',
                exit_code=2,
            )
        ),
    )

    with pytest.raises(
        CLIError,
        match='changed test package metadata load failed: invalid package metadata',
    ):
        run_changed_tests._package_test_records(tmp_path)  # noqa: SLF001


@pytest.mark.parametrize(
    ('fallback', 'expected_path'),
    [
        ('unit', ('tests', 'unit')),
        ('tests', ('tests',)),
    ],
)
def test_run_uses_fallback_targets_when_no_impacted_tests(
    monkeypatch,
    tmp_path,
    fallback: str,
    expected_path,
):
    evidence = _FakeEvidence()
    args = _build_args(fallback)
    captured = {'pytest_args': None, 'command': None}

    monkeypatch.setattr(run_changed_tests.EvidenceSession, 'from_args', lambda **_kwargs: evidence)
    monkeypatch.setattr(run_changed_tests, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(run_changed_tests, '_resolve_base', lambda *_args, **_kwargs: 'origin/main')
    monkeypatch.setattr(run_changed_tests, '_load_impact_map', list)
    monkeypatch.setattr(run_changed_tests, 'git_diff_files', lambda *_args, **_kwargs: [])
    monkeypatch.setattr(run_changed_tests, 'apply_pythonpath', lambda **_kwargs: {})
    monkeypatch.setattr(run_changed_tests, 'make_evidence_execute', lambda _evidence: None)

    def _fake_append_run_tests_args(run_args, _args, pytest_args):  # noqa: ANN001
        captured['pytest_args'] = list(pytest_args)
        run_args.extend(['--pytest-args', *pytest_args])

    def _fake_run_labeled_command(_label, command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return 0

    monkeypatch.setattr(run_changed_tests, 'append_run_tests_args', _fake_append_run_tests_args)
    monkeypatch.setattr(run_changed_tests, 'run_labeled_command', _fake_run_labeled_command)

    code = run_changed_tests._run(args, [])  # noqa: SLF001

    assert code == 0
    assert captured['pytest_args'] == [str(tmp_path.joinpath(*expected_path))]
    assert captured['command'] is not None
    basetemp_index = captured['command'].index('--basetemp')
    assert captured['command'][basetemp_index + 1] == run_changed_tests._RUN_TESTS_BASETEMP  # noqa: SLF001


def test_collect_tests_prefers_exact_script_targets_over_fallback_mapping(tmp_path: Path):
    exact = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_run_changed_tests.py',
        'def test_exact():\n    assert True\n',
    )
    fallback_dir = tmp_path / 'tests' / 'unit' / 'scripts'

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['scripts/run/run_changed_tests.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[
            {
                'match': 'scripts/**',
                'tests': ['tests/unit/scripts'],
                'fallback': True,
            },
        ],
    )

    assert selected == {exact}
    assert fallback_dir not in selected


def test_collect_tests_adds_companion_mappings_without_reintroducing_fallback(tmp_path: Path):
    exact = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_bootstrap_agentic_team_workspace.py',
        'def test_exact():\n    assert True\n',
    )
    host = _write_file(
        tmp_path
        / 'tests'
        / 'unit'
        / 'scripts'
        / 'test_bootstrap_agentic_team_workspace_host_resolution.py',
        'def test_host():\n    assert True\n',
    )
    port = _write_file(
        tmp_path
        / 'tests'
        / 'unit'
        / 'scripts'
        / 'test_bootstrap_agentic_team_workspace_port_wait.py',
        'def test_port():\n    assert True\n',
    )
    fallback_dir = tmp_path / 'tests' / 'unit' / 'scripts'

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['scripts/ops/bootstrap_agentic_team_workspace.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[
            {
                'match': 'scripts/ops/bootstrap_agentic_team_workspace.py',
                'tests': [
                    'tests/unit/scripts/test_bootstrap_agentic_team_workspace_host_resolution.py',
                    'tests/unit/scripts/test_bootstrap_agentic_team_workspace_port_wait.py',
                ],
            },
            {
                'match': 'scripts/**',
                'tests': ['tests/unit/scripts'],
                'fallback': True,
            },
        ],
    )

    assert selected == {exact, host, port}
    assert fallback_dir not in selected


def test_collect_tests_uses_explicit_package_mapping_before_package_fallback(tmp_path: Path):
    package_dir = tmp_path / 'tests' / 'unit' / 'di_effect_tooling'
    package_dir.mkdir(parents=True, exist_ok=True)
    mapped = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_harden_collaboration.py',
        'def test_mapped():\n    assert True\n',
    )

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py'
        ],
        include_integration=False,
        include_e2e=False,
        impact_map=[
            {
                'match': 'packages/di-effect-tooling/src/di_effect_tooling/repo/collaboration_hardening_opportunity_engine.py',
                'tests': ['tests/unit/scripts/test_harden_collaboration.py'],
            },
        ],
    )

    assert selected == {mapped}
    assert package_dir not in selected


def test_collect_tests_resolves_flattened_package_module_name(tmp_path: Path):
    _write_package_pyproject(tmp_path, 'di-effect-tooling', 'di-effect-tooling')
    exact = _write_file(
        tmp_path / 'tests' / 'unit' / 'di_effect_tooling' / 'test_git_commands.py',
        'def test_git_commands():\n    assert True\n',
    )
    run_changed_tests._package_test_records.cache_clear()  # noqa: SLF001

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['packages/di-effect-tooling/src/di_effect_tooling/git/commands.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[],
    )

    assert selected == {exact}


def test_collect_tests_maps_pre_push_hook_namespace_module_to_pre_push_tests(tmp_path: Path):
    exact = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_pre_push_hook.py',
        'def test_pre_push():\n    assert True\n',
    )

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['.githooks/_pre_push/flow.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[],
    )

    assert selected == {exact}


def test_collect_tests_maps_pre_commit_hook_namespace_module_to_pre_commit_tests(tmp_path: Path):
    exact = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_pre_commit_hook.py',
        'def test_pre_commit():\n    assert True\n',
    )

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['.githooks/_pre_commit/flow.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[],
    )

    assert selected == {exact}


def test_collect_tests_maps_shared_hook_namespace_module_to_hook_tests(tmp_path: Path):
    pre_commit = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_pre_commit_hook.py',
        'def test_pre_commit():\n    assert True\n',
    )
    pre_push = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_pre_push_hook.py',
        'def test_pre_push():\n    assert True\n',
    )
    shared_steps = _write_file(
        tmp_path / 'tests' / 'unit' / 'scripts' / 'test_hook_steps.py',
        'def test_hook_steps():\n    assert True\n',
    )

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['.githooks/_hook/steps.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[],
    )

    assert selected == {pre_commit, pre_push, shared_steps}


def test_collect_tests_uses_parent_directory_for_test_support_modules(tmp_path: Path):
    support_dir = tmp_path / 'tests' / 'unit' / 'scripts'
    _write_file(support_dir / '_run_policy_support.py')

    selected = run_changed_tests._collect_tests(  # noqa: SLF001
        tmp_path,
        ['tests/unit/scripts/_run_policy_support.py'],
        include_integration=False,
        include_e2e=False,
        impact_map=[],
    )

    assert selected == {support_dir}
