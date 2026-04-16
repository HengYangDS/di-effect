"""Tests for scripts.run.policy.python_steps helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.python_steps as policy_python_steps
import di_effect_tooling.repo.policy.targets as policy_targets

# ============================================================================
# Tests
# ============================================================================


def test_should_inline_targets_rejects_large_argument_vectors() -> None:
    target = 'packages/' + ('x' * 1000) + '.py'
    repeat = (policy_targets.MAX_INLINE_TARGETS_LEN // (len(target) + 2)) + 1
    targets = [target] * repeat

    assert policy_targets._should_inline_targets(targets) is False  # noqa: SLF001


def test_build_py36_step_falls_back_to_changed_scope_when_targets_are_too_long(
    tmp_path,
    monkeypatch,
) -> None:
    emitted = []
    monkeypatch.setattr(policy_python_steps, 'emit_line', emitted.append)
    monkeypatch.setattr(
        policy_targets,
        '_collect_py36_targets',
        lambda _root, _changed_files: ['scripts/demo.py'] * 250,
    )
    monkeypatch.setattr(policy_targets, '_should_inline_targets', lambda _targets: False)

    step = policy_python_steps._build_py36_step(  # noqa: SLF001
        tmp_path,
        changed_only=True,
        changed_files=['scripts/demo.py'],
        base='origin/main',
        head='HEAD',
    )

    assert step is not None
    assert step['command'] == [
        policy_python_steps.sys.executable,
        'scripts/checks/check_py36_compat.py',
        '--changed-only',
        '--base',
        'origin/main',
        '--head',
        'HEAD',
    ]
    assert any('Python 3.6 compatibility targets too long' in line for line in emitted)


def test_append_mypy_step_falls_back_to_full_scope_when_targets_are_too_long(
    tmp_path,
    monkeypatch,
) -> None:
    steps = []
    emitted = []
    monkeypatch.setattr(policy_python_steps, 'emit_line', emitted.append)
    monkeypatch.setattr(
        policy_targets,
        '_collect_changed_package_python_targets',
        lambda _root, _changed_files: ['packages/demo/src/demo.py'] * 250,
    )
    monkeypatch.setattr(policy_targets, '_should_inline_targets', lambda _targets: False)

    policy_python_steps._append_mypy_step(  # noqa: SLF001
        steps,
        root=tmp_path,
        changed_files=['packages/demo/src/demo.py'],
        mypy_changed_only=True,
    )

    assert len(steps) == 1
    assert steps[0]['command'] == [
        policy_python_steps.sys.executable,
        'scripts/run/run_mypy.py',
    ]
    assert any('mypy targets too long' in line for line in emitted)
