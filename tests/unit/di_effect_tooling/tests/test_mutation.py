"""Tests for the mutation test runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.env.files as repo_env_files
import di_effect_tooling.tests.mutation as module
from tests._factories import default_args
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.evidence import capture_evidence_session

# ============================================================================
# Test Data
# ============================================================================

_MUTATION_ARG_DEFAULTS = {
    'paths': None,
    'runner': None,
    'remainder': [],
    'evidence_dir': None,
    'evidence_tag': None,
}

# ============================================================================
# Tests
# ============================================================================


def test_build_command_appends_paths_runner_and_remainder() -> None:
    command = module.build_command(
        executable='mutmut',
        paths=['packages/demo_a', 'packages/demo_b'],
        runner='python -m pytest tests/unit',
        remainder=['--use-coverage', '--max-children', '4'],
    )

    assert command == [
        'mutmut',
        'run',
        '--paths-to-mutate',
        'packages/demo_a',
        '--paths-to-mutate',
        'packages/demo_b',
        '--runner',
        'python -m pytest tests/unit',
        '--use-coverage',
        '--max-children',
        '4',
    ]


def test_run_returns_failure_when_mutmut_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir)
    finalize_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run(
        default_args(_MUTATION_ARG_DEFAULTS, evidence_dir=str(evidence_dir)), root=tmp_path
    )

    assert code == 1
    assert messages == ['mutmut is not installed. Install it with: pip install mutmut']
    assert finalize_calls[0]['exit_code'] == 1
    assert finalize_calls[0]['extra'] == {'reason': 'mutmut_missing'}


def test_run_uses_defaults_records_assumptions_and_executes_command(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir)
    finalize_calls = []
    assumption_calls = []
    commands = []
    execute_marker = object()

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module,
        'EvidenceSession',
        TestNamespace(from_args=lambda **kwargs: fake_evidence),
    )
    monkeypatch.setattr(module, 'require_executable', lambda *args, **kwargs: 'mutmut')
    monkeypatch.setattr(repo_env_files.os, 'environ', {}, raising=False)
    monkeypatch.setattr(
        module, 'package_module_path', lambda package, root: root / 'packages' / package
    )
    monkeypatch.setattr(
        module, 'record_assumption', lambda *args, **kwargs: assumption_calls.append(kwargs)
    )
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, **kwargs: commands.append((label, list(command), kwargs)) or 0,
    )
    monkeypatch.setattr(module, 'make_evidence_execute', lambda evidence: execute_marker)
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run(
        default_args(
            _MUTATION_ARG_DEFAULTS, remainder=['--use-coverage'], evidence_dir=str(evidence_dir)
        ),
        root=tmp_path,
    )

    expected_path = str(tmp_path / 'packages' / module.CORE_PACKAGE)

    assert code == 0
    assert len(assumption_calls) == 2
    assert messages == [
        f'paths={expected_path}',
        f'runner={module.DEFAULT_RUNNER}',
    ]
    assert commands == [
        (
            'Running mutation tests',
            [
                'mutmut',
                'run',
                '--paths-to-mutate',
                expected_path,
                '--runner',
                module.DEFAULT_RUNNER,
                '--use-coverage',
            ],
            {
                'cwd': tmp_path,
                'env': {'PYTHONDONTWRITEBYTECODE': '1'},
                'emit': fake_evidence.emit,
                'execute': execute_marker,
                'emit_failure': False,
            },
        )
    ]
    assert finalize_calls[0]['exit_code'] == 0
