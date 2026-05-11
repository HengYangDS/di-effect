"""Tests for the web_flask orchestration runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.workflow.execution.orchestration.web_flask as module
from tests._json import parse_json_document_text
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.evidence import capture_evidence_session

# ============================================================================
# Private Helpers
# ============================================================================


def _args(**overrides: object) -> object:
    payload = {
        'host': module.DEFAULTS.host,
        'port': module.DEFAULTS.port,
        'smoke_test': False,
        'timeout': module.DEFAULTS.timeout,
        'evidence_dir': None,
        'evidence_tag': None,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_run_smoke_test_finalizes_and_records_default_assumption(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir)
    finalize_calls = []
    assumption_calls = []
    sys_path_roots = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)

    def _capture_sys_path_root(root: Path) -> None:
        sys_path_roots.append(root)

    monkeypatch.setattr(module, 'apply_sys_path', _capture_sys_path_root)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module,
        'record_assumption',
        lambda *args, **kwargs: assumption_calls.append({'args': args, 'kwargs': kwargs}),
    )
    monkeypatch.setattr(
        module,
        '_run_smoke_test',
        lambda host, port, timeout: (
            200,
            '{"status":"ok"}',
            200,
            '{"service":"factor_api"}',
        ),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    exit_code = module.run(
        _args(smoke_test=True, evidence_dir=str(evidence_dir)),
        root=tmp_path,
    )

    assert exit_code == 0
    assert sys_path_roots == [tmp_path]
    assert assumption_calls
    assert messages == [
        '/health -> 200 {"status":"ok"}',
        '/ -> 200 {"service":"factor_api"}',
    ]
    assert finalize_calls[0]['exit_code'] == 0
    assert finalize_calls[0]['extra'] == {
        'smoke_test': True,
        'host': module.DEFAULTS.host,
        'port': module.DEFAULTS.port,
    }


def test_run_service_finalizes_failure_when_serve_raises(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    fake_evidence, messages = capture_evidence_session(tmp_path / 'evidence')
    finalize_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'apply_sys_path', lambda root: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module,
        '_serve_service',
        lambda host, port, *, emit: (_ for _ in ()).throw(RuntimeError('boom')),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    exit_code = module.run(
        _args(host='127.0.0.1', port=8123),
        root=tmp_path,
    )

    assert exit_code == 1
    assert messages == ['ERROR: boom']
    assert finalize_calls[0]['exit_code'] == 1
    assert finalize_calls[0]['extra'] == {
        'smoke_test': False,
        'host': '127.0.0.1',
        'port': 8123,
    }


def test_run_smoke_test_exercises_web_flask_app_on_unspecified_bind_host() -> None:
    health_status, health_body, root_status, root_body = module._run_smoke_test(  # noqa: SLF001
        '0.0.0.0',
        0,
        2.0,
    )

    assert health_status == 200
    assert parse_json_document_text(health_body) == {'status': 'ok'}
    assert root_status == 200
    payload = parse_json_document_text(root_body)
    assert payload['request_id'] == 'req-123'
    assert payload['user_id'] == 'user-1'
    assert payload['trace_id'] == 'trace-9'
    assert payload['universe'] == 'a_share'
    assert payload['service'] == 'factor_api'
    assert payload['metadata'] == {}
