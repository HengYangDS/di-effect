"""Tests for the manage-host-env doctor command."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from typer.testing import CliRunner

import di_effect_tooling.repo.host_env.__main__ as host_env_main
import di_effect_tooling.repo.host_env.control as host_env_control
from di_effect_stdlib.config.loaders.formats.toml import write_toml_text

# ============================================================================
# Private Helpers
# ============================================================================


def _mark_repo_root(root: Path) -> None:
    (root / 'packages').mkdir(parents=True, exist_ok=True)
    write_toml_text(root / 'pyproject.toml', '[project]\nname = "tmp-repo"\nversion = "0.0.0"\n')


# ============================================================================
# Tests
# ============================================================================


def test_main_doctor_runs(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _mark_repo_root(tmp_path)
    from di_effect_tooling.repo.host_env.contract import HostEnvContract
    from di_effect_tooling.repo.host_env.runtime.status import HostEnvStatus

    contract = HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        manager='pixi',
        workspace_name='di-effect',
        env_name='di-effect',
        python_version='3.12',
        manifest_path=tmp_path / 'pixi.toml',
        lock_path=tmp_path / 'pixi.lock',
        requirements_group='dev',
        forbidden_local_env_paths=(),
    )

    status = HostEnvStatus(
        contract=contract,
        manager='pixi',
        ready=True,
        env_exists=True,
        python_path='/fake/python',
        python_version='3.12.0',
        requirements_path='fake.lock',
        requirements_synced=True,
        sync_proof_path='proof.json',
        requirements_hash='abc',
        command_path='bin/di-effect',
        command_ready=True,
        issues=(),
    )

    monkeypatch.setattr(host_env_control, 'doctor_host_env', lambda *args, **kwargs: status)

    result = CliRunner().invoke(host_env_main.app, ['doctor', '--repo-root', str(tmp_path)])

    assert result.exit_code == 0
    captured = capsys.readouterr()
    assert 'status=ready' in result.output or 'status=ready' in captured.out


def test_control_parser_defaults_to_bootstrap_shell_prog() -> None:
    assert host_env_control.build_parser().prog == 'di-effect env'
