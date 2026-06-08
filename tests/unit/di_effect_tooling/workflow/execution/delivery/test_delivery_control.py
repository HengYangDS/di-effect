"""Tests for delivery workflow control."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.workflow.execution.delivery.control as module
from di_effect_tooling.repo.env.paths import INTEGRATION_ENV_LOCAL_REL
from di_effect_tooling.workflow.execution.example_catalog import DATA_PLATFORM_E2E_EXAMPLE_PATH
from di_effect_tooling.workflow.execution.example_catalog import (
    DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS,
)
from di_effect_tooling.workflow.execution.example_catalog import DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS
from di_effect_tooling.workflow.execution.example_catalog import (
    DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS,
)
from tests._json import load_json_document_file
from tests._json import load_json_mapping_file
from tests._namespace import TestNamespace
from tests._tooling_evidence_session_capture import capture_evidence_session

# ============================================================================
# Private Helpers
# ============================================================================


def _examples_args(**overrides: object) -> object:
    payload = {
        'include_e2e': False,
        'verbose_output': False,
        'env_file': None,
        'evidence_dir': None,
        'evidence_tag': None,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


def _golden_args(**overrides: object) -> object:
    payload = {
        'artifacts_dir': 'var/artifacts/golden_path',
        'run_id': None,
        'clean': False,
        'verbose_output': False,
        'evidence_dir': None,
        'evidence_tag': None,
    }
    payload.update(overrides)
    return TestNamespace(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_prepare_examples_e2e_env_uses_shared_runtime_loader(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    captured = {}
    waited = []
    evidence = capture_evidence_session(tmp_path, write_prefix='log:')[0]

    def _fake_load_runtime_env(  # noqa: ANN001
        *,
        root: object,
        base_env: object,
        env_file: object,
        default_env_file: object,
        require_existing_env_file: object,
        resolver: object,
    ) -> object:
        captured['root'] = root
        captured['base_env'] = dict(base_env)
        captured['env_file'] = env_file
        captured['default_env_file'] = default_env_file
        captured['require_existing_env_file'] = require_existing_env_file
        captured['resolver'] = resolver
        return (
            {
                'PYTHONPATH': 'repo-path',
                'DI_EFFECT_IT_DOLPHINDB_URL': 'http://localhost:8848',
            },
            tmp_path / '.env.integration.local',
        )

    monkeypatch.setattr(module, 'load_runtime_env', _fake_load_runtime_env)
    monkeypatch.setattr(
        module,
        '_wait_for_dolphindb',
        lambda env, *, emit: waited.append({'env': dict(env), 'emit': emit}),
    )

    env = {'PYTHONPATH': 'repo-path'}
    resolved = module.prepare_examples_e2e_env(
        tmp_path,
        _examples_args(env_file='.config/env/integration/.env.integration.local'),
        env,
        evidence,
    )

    assert resolved == tmp_path / '.env.integration.local'
    assert env['DI_EFFECT_IT_DOLPHINDB_URL'] == 'http://localhost:8848'
    assert env['DI_EFFECT_E2E_USE_DOLPHINDB'] == '1'
    assert waited == [{'env': dict(env), 'emit': evidence.emit}]
    assert captured['root'] == tmp_path
    assert captured['env_file'] == '.config/env/integration/.env.integration.local'
    assert captured['default_env_file'] == INTEGRATION_ENV_LOCAL_REL
    assert captured['require_existing_env_file'] is True
    assert captured['resolver'] is module.resolve_env_file_layers


def test_run_examples_finalizes_failure_when_prepare_e2e_env_raises(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir, write_prefix='log:')
    finalize_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'apply_pythonpath', lambda *, root: {'PYTHONPATH': 'repo-path'})
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module,
        'prepare_examples_e2e_env',
        lambda root, args, env, evidence: (_ for _ in ()).throw(RuntimeError('boom')),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run_examples(
        _examples_args(include_e2e=True, evidence_dir=str(evidence_dir)),
        root=tmp_path,
    )

    assert code == 1
    assert messages == ['ERROR: boom']
    assert finalize_calls[0]['exit_code'] == 1
    summary = load_json_mapping_file(evidence_dir / 'data-platform-examples.json')
    assert summary['include_e2e'] is True
    assert summary['runs'] == []


def test_run_golden_path_writes_summary_and_finalizes_evidence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir, write_prefix='log:')
    finalize_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'apply_sys_path', lambda root: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(
        module,
        '_run_a_share_fundamental_pit',
        lambda artifacts_dir: {'status': 'ok', 'artifacts_dir': str(artifacts_dir)},
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run_golden_path(
        _golden_args(
            run_id='demo run',
            verbose_output=True,
            evidence_dir=str(evidence_dir),
        ),
        root=tmp_path,
    )

    artifacts_dir = tmp_path / 'var/artifacts/golden_path/demo_run'

    assert code == 0
    assert messages == [
        'run_id=demo_run',
        f'artifacts_dir={artifacts_dir}',
        'Golden path completed successfully.',
    ]
    assert finalize_calls[0]['exit_code'] == 0
    assert finalize_calls[0]['extra']['run_id'] == 'demo_run'
    summary = load_json_document_file(artifacts_dir / 'golden-path-summary.json')
    assert summary['status'] == 'ok'


def test_run_golden_path_finalizes_failure_when_execution_raises(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    evidence_dir = tmp_path / 'evidence'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    fake_evidence, messages = capture_evidence_session(evidence_dir, write_prefix='log:')
    finalize_calls = []

    monkeypatch.setattr(module, 'validate_evidence_options', lambda *args, **kwargs: None)
    monkeypatch.setattr(module, 'apply_sys_path', lambda root: None)
    monkeypatch.setattr(
        module, 'EvidenceSession', TestNamespace(from_args=lambda **kwargs: fake_evidence)
    )
    monkeypatch.setattr(module, 'utc_now_token', lambda separator, suffix: 'auto-run')
    monkeypatch.setattr(
        module,
        '_run_a_share_fundamental_pit',
        lambda artifacts_dir: (_ for _ in ()).throw(RuntimeError('broken')),
    )
    monkeypatch.setattr(
        module,
        'finalize_evidence_run',
        lambda *args, **kwargs: finalize_calls.append(kwargs),
    )

    code = module.run_golden_path(
        _golden_args(evidence_dir=str(evidence_dir)),
        root=tmp_path,
    )

    assert code == 1
    assert messages == ['ERROR: broken']
    assert finalize_calls[0]['exit_code'] == 1
    assert finalize_calls[0]['extra']['run_id'] == 'auto-run'


def test_example_paths_use_catalog_and_append_e2e(tmp_path: Path) -> None:
    paths = module._example_paths(tmp_path, include_e2e=True)  # noqa: SLF001

    assert (
        *DATA_PLATFORM_PAYLOAD_EXAMPLE_PATHS,
        *DATA_PLATFORM_EXIT_CODE_EXAMPLE_PATHS,
    ) == DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS
    assert paths[:-1] == [tmp_path / item for item in DATA_PLATFORM_RUNNABLE_EXAMPLE_PATHS]
    assert paths[-1] == tmp_path / DATA_PLATFORM_E2E_EXAMPLE_PATH


def test_run_a_share_fundamental_pit_loads_examples_module_dynamically(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = {}

    def _fake_runner(*, base_dir: Path, keep_artifacts: bool) -> dict[str, object]:
        calls['base_dir'] = base_dir
        calls['keep_artifacts'] = keep_artifacts
        return {'status': 'ok'}

    monkeypatch.setattr(
        module.importlib,
        'import_module',
        lambda name: TestNamespace(run_a_share_fundamental_pit=_fake_runner),
    )

    payload = module._run_a_share_fundamental_pit(tmp_path)  # noqa: SLF001

    assert payload == {'status': 'ok'}
    assert calls == {
        'base_dir': tmp_path,
        'keep_artifacts': True,
    }
