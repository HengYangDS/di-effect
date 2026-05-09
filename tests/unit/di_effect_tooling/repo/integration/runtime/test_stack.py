"""Tests for integration stack runtime control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.integration.runtime.stack as module
from tests._factories import default_args
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

_INTEGRATION_STACK_ARG_DEFAULTS = {
    'action': 'up',
    'env_file': None,
    'compose_file': 'tools/autonomy/docker-compose.integration.yml',
    'profile': '',
    'parallel_limit': '1',
    'tail': '200',
    'auto_down': True,
    'evidence_dir': 'var/evidence/integration-stack',
    'evidence_tag': 'smoke',
}

# ============================================================================
# Tests
# ============================================================================


def test_run_records_assumptions_and_auto_down(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []
    finalize_calls = []
    assumptions = []
    fake_evidence = TestNamespace(
        evidence_dir=tmp_path / 'evidence',
        emit=lambda message: calls.append(('emit', message)),
    )
    context = TestNamespace(
        root=tmp_path,
        env={'BASE': '1'},
        resolved_env_file=None,
        compose_file=tmp_path / 'tools' / 'autonomy' / 'docker-compose.integration.yml',
        profiles=(),
        project_name='autonomy',
    )

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(
        module, 'build_integration_runtime_context', lambda *args, **kwargs: context
    )
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(module, 'make_evidence_execute', lambda evidence: object())
    monkeypatch.setattr(
        module,
        'run_labeled_command',
        lambda label, command, **kwargs: calls.append((label, list(command))) or 0,
    )
    monkeypatch.setattr(
        module,
        'record_missing_env_file_assumption',
        lambda evidence: assumptions.append('env'),
    )
    monkeypatch.setattr(
        module,
        'record_missing_profiles_assumption',
        lambda evidence: assumptions.append('profiles'),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run(default_args(_INTEGRATION_STACK_ARG_DEFAULTS))

    assert code == 0
    assert assumptions == ['env', 'profiles']
    assert calls == [
        ('emit', f'compose_file={context.compose_file}'),
        (
            'Starting integration stack',
            ['docker', 'compose', '-f', str(context.compose_file), 'up', '-d'],
        ),
        ('emit', 'Auto-down enabled; tearing down stack.'),
        (
            'Auto-down integration stack',
            ['docker', 'compose', '-f', str(context.compose_file), 'down', '--remove-orphans'],
        ),
    ]
    assert finalize_calls == [
        {
            'exit_code': 0,
            'extra': {'action': 'up'},
        }
    ]


def test_validate_action_rejects_unknown_action() -> None:
    try:
        module.validate_action('boom')
    except ValueError as exc:
        assert str(exc) == 'action must be one of: up, down, ps, logs'
    else:  # pragma: no cover - defensive assertion
        raise AssertionError('validate_action should reject unknown actions')
