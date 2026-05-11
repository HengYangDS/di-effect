"""Tests for ``di_effect_tooling.repo.host_env.runtime.requirements_sync``."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.host_env.runtime.requirements_sync as requirements
from di_effect_tooling.repo.host_env.contract import HostEnvContract
from tests._json import load_json_mapping_file

# ============================================================================
# Private Helpers
# ============================================================================


def _contract(tmp_path: Path) -> HostEnvContract:
    return HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=tmp_path / 'pixi.toml',
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(tmp_path / '.venv',),
    )


# ============================================================================
# Tests
# ============================================================================


def test_write_host_env_sync_proof_materializes_expected_mapping(tmp_path: Path) -> None:
    contract = _contract(tmp_path)

    requirements._write_host_env_sync_proof(  # noqa: SLF001
        contract,
        python_path='/usr/bin/python3',
        python_version='3.12.8',
        requirements_hash='lock-hash',
        python_fingerprint_helper=lambda _python_path: 'fingerprint',
    )

    proof_path = requirements.resolve_host_env_sync_proof_path(contract)
    payload = load_json_mapping_file(proof_path)

    assert proof_path.is_file()
    assert payload['schema_version'] == 1
    assert payload['env_name'] == 'di-effect'
    assert payload['requirements_group'] == 'dev'
    assert payload['requirements_hash'] == 'lock-hash'
    assert payload['python_path'] == '/usr/bin/python3'
    assert payload['python_version'] == '3.12.8'
    assert payload['python_fingerprint'] == 'fingerprint'
    assert isinstance(payload['updated_at'], int)


def test_sync_host_env_requirements_calls_requirements_management_directly(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    captured = {}

    def _fake_install_requirements_group(**kwargs: object) -> int:
        captured.update(kwargs)
        return 0

    monkeypatch.setattr(
        requirements,
        'install_requirements_group',
        _fake_install_requirements_group,
    )

    requirements._sync_host_env_requirements(contract, '/tmp/host-env/bin/python')  # noqa: SLF001

    assert captured == {
        'root': tmp_path,
        'group': 'dev',
        'python_cmd': '/tmp/host-env/bin/python',
        'require_lock': True,
    }


def test_sync_host_env_requirements_raises_when_install_fails(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    contract = _contract(tmp_path)
    monkeypatch.setattr(requirements, 'install_requirements_group', lambda **_kwargs: 7)

    try:
        requirements._sync_host_env_requirements(contract, '/tmp/host-env/bin/python')  # noqa: SLF001
    except RuntimeError as exc:
        assert str(exc) == 'Host env requirements install failed (7): group=dev'
    else:
        raise AssertionError('expected RuntimeError when requirements install fails')
