"""Tests for full rollout spec-driven row generation."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.autonomy.rollout.assembly.full.context as context_module
import di_effect_tooling.repo.autonomy.rollout.assembly.full.kinds.projection as kind_projection
import di_effect_tooling.repo.autonomy.rollout.assembly.full.projection as module
import di_effect_tooling.repo.autonomy.rollout.planning.projection.assembly as planning_assembly

# ============================================================================
# Private Helpers
# ============================================================================


def _labels(rows: object) -> object:
    return [str(row['label']) for row in rows]


def _row(rows: object, label: str) -> object:
    return next(item for item in rows if item['label'] == label)


def _patch_command_builders(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(context_module, 'autonomy_gate_image', lambda: 'helper:latest')
    monkeypatch.setattr(
        module,
        'build_ci_emulator_command',
        lambda **kwargs: [
            'ci-emulators',
            kwargs['ci_emulators_mode'],
            'allow-both' if kwargs['allow_both'] else 'single',
        ],
    )
    monkeypatch.setattr(module, 'build_runtime_tox_command', lambda: ['tox-matrix'])
    monkeypatch.setattr(
        module,
        'build_learning_tune_command',
        lambda **kwargs: [
            'learning-tune',
            kwargs['invocation_trigger'],
            kwargs['invocation_reason'],
        ],
    )
    monkeypatch.setattr(
        module,
        'build_shared_stage_commands',
        lambda **kwargs: [
            {
                'stage': 'baseline',
                'label': 'docker runtime doctor',
                'command': ['shared', 'doctor'],
            },
            {
                'stage': 'runtime_matrix',
                'label': 'verify gitlab-ci-local helper image availability',
                'command': ['shared', 'helper-image'],
            },
            {
                'stage': 'runtime_matrix',
                'label': 'run CI emulators gate',
                'command': ['shared', 'ci-emulators'],
            },
            {'stage': 'baseline', 'label': 'non-smoke shared lane', 'command': ['shared', 'other']},
        ],
    )
    monkeypatch.setattr(
        kind_projection,
        'build_autonomy_service_exec_command',
        lambda *, service_name, inner_command: ['service', service_name, *inner_command],
    )
    monkeypatch.setattr(
        module,
        'build_autonomy_service_exec_command',
        lambda *, service_name, inner_command: ['service', service_name, *inner_command],
    )
    monkeypatch.setattr(planning_assembly, 'build_standard_stage_row', _standard_stage_row)
    monkeypatch.setattr(
        kind_projection,
        'build_tool_stage_row',
        lambda tool_id, *args, python_executable, **metadata: {
            'command': [python_executable, 'tool', tool_id, *args],
            **metadata,
        },
    )
    monkeypatch.setattr(
        kind_projection,
        'build_public_module_stage_row',
        lambda module_name, *args, python_executable, **metadata: {
            'command': [python_executable, 'public', module_name, *args],
            **metadata,
        },
    )


def _standard_stage_row(
    spec: object, *, python_executable: object, metadata: object, mode: object = ''
) -> object:
    args = spec.selected_args(mode=mode)
    if spec.kind == 'tool':
        command = [python_executable, 'tool', spec.target, *args]
    elif spec.kind == 'module':
        command = [python_executable, '-m', spec.target, *args]
    elif spec.kind == 'public_module':
        command = [python_executable, 'public', spec.target, *args]
    else:
        return None
    return {'command': command, **metadata}


# ============================================================================
# Tests
# ============================================================================


def test_runtime_tox_command_uses_command_plane_projection() -> None:
    assert module.build_runtime_tox_command() == ['di-effect', 'test', 'tox-matrix']


def test_stage_commands_smoke_selects_smoke_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_command_builders(monkeypatch)

    rows = module.build_full_stage_commands(
        profile='smoke',
        ci_emulators_mode='check',
        invocation_trigger='event',
        invocation_reason='manual-smoke',
        runtime_matrix_retry_policy={},
    )
    labels = _labels(rows)

    assert labels == [
        'docker runtime doctor',
        'verify gitlab-ci-local helper image availability',
        'run CI emulators gate',
        'format selection policy check',
        'cross-platform portability fast gate',
        'problem-triggered acceptance gate',
        'autonomy lifecycle audit gate',
        'cleanup disposable artifacts',
        'final policy gate',
    ]
    assert 'non-smoke shared lane' not in labels
    assert all(bool(row.get('smoke')) for row in rows)


def test_stage_commands_full_builds_profile_aware_dynamic_rows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch_command_builders(monkeypatch)

    rows = module.build_full_stage_commands(
        profile='full',
        ci_emulators_mode='both',
        invocation_trigger='periodic',
        invocation_reason='nightly',
        runtime_matrix_retry_policy={},
    )
    ci_parity = _row(rows, 'ci pipeline parity lane')
    refactor_scan = _row(rows, 'scan refactor opportunities')
    memory = _row(rows, 'maintain autonomy memory')
    validation = _row(rows, 'problem-triggered acceptance gate')
    portability_gate = _row(rows, 'cross-platform portability fast gate')

    assert '--mode' in ci_parity['command']
    assert 'full' in ci_parity['command']
    assert '--auto-scan-refactor-opportunities' in ci_parity['command']
    assert refactor_scan['required'] is False
    assert refactor_scan['command'] == ['di-effect', 'repo', 'opportunity', 'refactor-scan']
    assert memory['command'] == ['service', 'autonomy', 'learning-tune', 'periodic', 'nightly']
    assert validation['command'][-2:] == ['--trigger', 'code_change']
    assert portability_gate['command'][-1] == '--changed-only'
