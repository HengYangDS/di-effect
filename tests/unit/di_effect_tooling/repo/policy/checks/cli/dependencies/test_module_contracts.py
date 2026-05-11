"""Tests for di_effect_tooling.repo.policy.checks.cli.dependencies.module_contracts."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.dependencies.module_contracts as module
import di_effect_tooling.repo.policy.contracts.dependencies.modules as module_dependency_policy
from tests._factories import write_text_fixture
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import assert_failure_report
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_reports
from tests.unit.di_effect_tooling.support.reporting import capture_check_skips
from tests.unit.di_effect_tooling.support.reporting import capture_message_sink

# ============================================================================
# Private Helpers
# ============================================================================


def _main_no_args() -> int:
    """Run the check with an explicit empty CLI argv."""
    return module.main([])


class _PolicyState:
    """Minimal module-dependency policy state for CLI orchestration tests."""

    scope_rows = ()
    allowed_target_ids_by_scope_id = {}


def _stub_policy_state(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module.module_dependency_contracts,
        'load_module_dependency_contracts',
        lambda root: _PolicyState(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_main_emits_failure_report_when_violations_are_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    violations = [
        'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/demo.py:1: violation'
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _stub_policy_state(monkeypatch)
    monkeypatch.setattr(
        module_dependency_policy, 'iter_governed_python_files', lambda *args, **kwargs: []
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: violations,
    )

    exit_code = _main_no_args()

    assert exit_code == 1
    assert_failure_report(reports, module, violations)


def test_main_emits_success_when_no_violations_are_found(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _stub_policy_state(monkeypatch)
    monkeypatch.setattr(
        module_dependency_policy, 'iter_governed_python_files', lambda *args, **kwargs: []
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: [],
    )

    exit_code = _main_no_args()

    assert exit_code == 0
    assert messages == ['Module dependency contracts passed.']


def test_main_passes_requested_paths_to_violation_collection(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _stub_policy_state(monkeypatch)

    def _fake_iter(root: object, requested_paths: object = None, **kwargs: object) -> object:
        captured['root'] = root
        captured['paths'] = list(requested_paths or [])
        return []

    monkeypatch.setattr(module_dependency_policy, 'iter_governed_python_files', _fake_iter)
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: [],
    )

    exit_code = module.main(
        ['packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py']
    )

    assert exit_code == 0
    assert captured['root'] == tmp_path
    assert captured['paths'] == [
        Path('packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py')
    ]
    assert messages == ['Module dependency contracts passed.']


def test_main_scopes_changed_only_to_changed_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _stub_policy_state(monkeypatch)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base, head, include_untracked=False: [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/demo.py'
        ],
    )
    monkeypatch.setattr(
        module.policy_targets,
        '_requires_full_module_dependency_contracts_scan',
        lambda changed_files: False,
    )
    monkeypatch.setattr(
        module.policy_targets,
        'collect_module_dependency_contract_targets',
        lambda root, changed_files: [
            'packages/di-effect-tooling/src/di_effect_tooling/repo/demo.py'
        ],
    )

    def _fake_iter(root: object, requested_paths: object = None, **kwargs: object) -> object:
        captured['root'] = root
        captured['paths'] = list(requested_paths or [])
        return []

    monkeypatch.setattr(module_dependency_policy, 'iter_governed_python_files', _fake_iter)
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: [],
    )

    exit_code = module.main(['--changed-only'])

    assert exit_code == 0
    assert captured['root'] == tmp_path
    assert captured['paths'] == [
        Path('packages/di-effect-tooling/src/di_effect_tooling/repo/demo.py')
    ]
    assert messages == ['Module dependency contracts passed.']


def test_main_skips_when_changed_only_has_no_governed_targets(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_check_skips(monkeypatch, module)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'git_changed_files',
        lambda root, base, head, include_untracked=False: ['README.md'],
    )
    monkeypatch.setattr(
        module.policy_targets,
        '_requires_full_module_dependency_contracts_scan',
        lambda changed_files: False,
    )
    monkeypatch.setattr(
        module.policy_targets,
        'collect_module_dependency_contract_targets',
        lambda root, changed_files: [],
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('collect_module_scope_violations_for_files should not run')
        ),
    )

    exit_code = module.main(['--changed-only'])

    assert exit_code == 0
    assert messages == ['Module dependency contracts skipped: no changed governed files.']


def test_main_rejects_changed_only_with_explicit_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages, emit = capture_message_sink()

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module,
        'emit_check_error',
        lambda label, *, reason: emit(f'{label}: {reason}'),
    )

    exit_code = module.main(
        [
            '--changed-only',
            'packages/di-effect-tooling/src/di_effect_tooling/mcp/runtime/safe.py',
        ]
    )

    assert exit_code == 2
    assert messages == [
        'Module dependency contracts: --changed-only cannot be combined with explicit paths'
    ]


def test_main_skips_on_cache_hit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'safe.py'
    )
    write_text_fixture(target, 'value = 1\n')
    calls = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _stub_policy_state(monkeypatch)
    monkeypatch.setattr(
        module_dependency_policy,
        'iter_governed_python_files',
        lambda *args, **kwargs: [target],
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(
        module,
        'run_fingerprint_issue_check',
        lambda **kwargs: calls.append(kwargs) or 0,
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: (_ for _ in ()).throw(
            AssertionError('collect_module_scope_violations_for_files should not run')
        ),
    )

    exit_code = _main_no_args()

    assert exit_code == 0
    assert len(calls) == 1
    assert calls[0]['title'] == module.CHECK_TITLE
    assert calls[0]['cache_key'] == module_dependency_policy.cache_key([target])
    assert calls[0]['fingerprint_provider']() == 'abc'


def test_main_only_saves_cache_after_success(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    target = (
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'mcp'
        / 'runtime'
        / 'safe.py'
    )
    write_text_fixture(target, 'value = 1\n')
    calls = []

    monkeypatch.setenv(module.CACHE_ENV, '1')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _stub_policy_state(monkeypatch)
    monkeypatch.setattr(
        module_dependency_policy,
        'iter_governed_python_files',
        lambda *args, **kwargs: [target],
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'compute_fingerprint',
        lambda *args, **kwargs: 'abc',
    )
    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: ['packages/demo.py:1: violation'],
    )
    monkeypatch.setattr(
        module,
        'run_fingerprint_issue_check',
        lambda **kwargs: calls.append(kwargs) or (1 if kwargs['collect_issues']() else 0),
    )
    capture_reports(monkeypatch)

    exit_code = _main_no_args()

    assert exit_code == 1
    assert len(calls) == 1

    monkeypatch.setattr(
        module_dependency_policy,
        'collect_module_scope_violations_for_files',
        lambda *args, **kwargs: [],
    )

    exit_code = _main_no_args()

    assert exit_code == 0
    assert len(calls) == 2
    assert calls[1]['cache_version'] == module.CACHE_VERSION
    assert calls[1]['cache_key'] == module_dependency_policy.cache_key([target])
