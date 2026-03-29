"""Tests for scripts.run.run_changed_tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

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

    code = run_changed_tests._run(args, [])  # noqa: SLF001

    assert code == 0
    assert captured['pytest_args'] == [str(tmp_path / 'tests' / 'unit' / 'di_effect_tooling')]
    assert evidence.latest_records == [
        (
            'changed_tests',
            {'status': 'success', 'exit_code': 0, 'base': 'MANIFEST', 'head': 'MANIFEST'},
        ),
    ]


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
