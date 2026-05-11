"""Tests for integration suite runtime control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.integration.runtime.suite as module
from tests._factories import default_args
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.evidence import capture_evidence_session

# ============================================================================
# Test Data
# ============================================================================

_INTEGRATION_SUITE_ARG_DEFAULTS = {
    'env_file': None,
    'compose_file': 'tools/autonomy/docker-compose.integration.yml',
    'profile': 'heavy',
    'parallel_limit': '2',
    'no_docker': False,
    'wait_timeout': 30,
    'pytest_args': None,
    'evidence_dir': 'var/evidence/integration-suite',
    'evidence_tag': 'smoke',
}

# ============================================================================
# Tests
# ============================================================================


def test_run_starts_stack_waits_and_runs_tests(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = []
    assumptions = []
    finalize_calls = []
    fake_evidence = capture_evidence_session(tmp_path / 'evidence')[0]
    context = TestNamespace(
        root=tmp_path,
        env={'BASE': '1'},
        resolved_env_file=None,
        compose_file=tmp_path / 'tools' / 'autonomy' / 'docker-compose.integration.yml',
        profiles=('heavy',),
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
        'wait_for_required_services_ready',
        lambda **kwargs: calls.append(('wait', kwargs)) or {'ready': True},
    )
    monkeypatch.setattr(
        module,
        'record_missing_env_file_assumption',
        lambda evidence: assumptions.append('env'),
    )
    monkeypatch.setattr(
        module,
        'record_assumption',
        lambda *args, **kwargs: assumptions.append(kwargs['context']),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run(default_args(_INTEGRATION_SUITE_ARG_DEFAULTS))

    assert code == 0
    assert assumptions == ['env', 'pytest args not provided']
    assert calls == [
        (
            'Starting integration stack',
            [
                'docker',
                'compose',
                '-f',
                str(context.compose_file),
                '--profile',
                'heavy',
                'up',
                '-d',
            ],
        ),
        (
            'wait',
            {
                'service_name': 'postgres',
                'required_services': [
                    'postgres',
                    'mysql',
                    'redis',
                    'rabbitmq',
                    'kafka',
                    'mssql',
                    'dolphindb',
                ],
                'compose_file': context.compose_file,
                'env_file': None,
                'project_name': 'autonomy',
                'timeout_seconds': 30,
                'require_healthy': True,
            },
        ),
        (
            'Running integration tests',
            [
                'di-effect',
                'test',
                'run',
                '--skip-registry-sync',
                '--no-coverage',
                '--pytest-args',
                '-n',
                '0',
                'tests/integration/test_connectors_integration.py',
                '--evidence-dir',
                str(fake_evidence.evidence_dir / 'tests'),
            ],
        ),
    ]
    assert finalize_calls == [{'exit_code': 0}]


def test_run_returns_one_when_docker_wait_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    finalize_calls = []
    fake_evidence = capture_evidence_session(tmp_path / 'evidence')[0]
    context = TestNamespace(
        root=tmp_path,
        env={'BASE': '1'},
        resolved_env_file=tmp_path / '.env.local',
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
    monkeypatch.setattr(module, 'run_labeled_command', lambda *args, **kwargs: 0)
    monkeypatch.setattr(
        module, 'wait_for_required_services_ready', lambda **kwargs: {'ready': False}
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run(default_args(_INTEGRATION_SUITE_ARG_DEFAULTS))

    assert code == 1
    assert finalize_calls == [{'exit_code': 1}]
