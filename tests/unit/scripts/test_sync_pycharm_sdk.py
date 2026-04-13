"""Tests for scripts.sync.sync_pycharm_sdk."""

# ============================================================================
# Imports
# ============================================================================

import xml.etree.ElementTree as ET
from pathlib import Path

from di_effect_tooling.repo.env_contract import HostEnvContract
from di_effect_tooling.repo.env_management import HostEnvStatus
from scripts.sync import sync_pycharm_sdk as module

# ============================================================================
# Helpers
# ============================================================================


def _contract(tmp_path: Path) -> HostEnvContract:
    return HostEnvContract(
        root=tmp_path,
        policy_path=tmp_path / '.config' / 'tooling' / 'repo' / 'host_env.toml',
        env_name='di-effect',
        python_version='3.12',
        environment_file=tmp_path / '.config' / 'tooling' / 'conda' / 'environment.yml',
        requirements_group='dev',
        manager_candidates=('conda',),
        forbidden_local_env_paths=(),
    )


def _metadata(python_path: str = '$USER_HOME$/.conda/envs/di-effect/bin/python'):
    return module.PythonSdkMetadata(
        python_path=python_path,
        python_version='3.12.13',
        root_urls=(
            'file:///opt/python/lib/python3.12',
            'file:///opt/python/lib/python3.12/site-packages',
        ),
    )


def _status(tmp_path: Path, python_path: str = '$USER_HOME$/.conda/envs/di-effect/bin/python'):
    contract = _contract(tmp_path)
    return HostEnvStatus(
        contract=contract,
        manager='conda',
        ready=True,
        env_exists=True,
        python_path=python_path,
        python_version='3.12.13',
        requirements_path=str(tmp_path / '.config' / 'requirements' / 'requirements-dev.lock'),
        requirements_synced=True,
        sync_proof_path=str(tmp_path / '.state' / 'host-env' / 'dev.json'),
        requirements_hash='abc123',
        issues=(),
    )


# ============================================================================
# Tests
# ============================================================================


def test_sync_canonical_pycharm_sdk_updates_existing_entry(monkeypatch, tmp_path: Path):
    config_root = tmp_path / 'pycharm'
    jdk_table = config_root / 'options' / 'jdk.table.xml'
    jdk_table.parent.mkdir(parents=True, exist_ok=True)
    jdk_table.write_text(
        """
<application>
  <component name="ProjectJdkTable">
    <jdk version="2">
      <name value="Python 3.12 (di-effect)" />
      <type value="Python SDK" />
      <version value="Python 3.12.0" />
      <homePath value="$PROJECT_DIR$/broken/python" />
      <roots><classPath><root type="composite" /></classPath></roots>
      <additional ASSOCIATED_PROJECT_PATH="$PROJECT_DIR$" IS_UV="true" />
    </jdk>
  </component>
</application>
""".strip()
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'load_host_env_contract', lambda root=None: _contract(tmp_path))
    monkeypatch.setattr(module, '_query_python_sdk_metadata', lambda _python: _metadata())

    result = module._sync_canonical_pycharm_sdk(  # noqa: SLF001
        root=tmp_path,
        check=False,
        pycharm_config_root=str(config_root),
        python_path='$USER_HOME$/.conda/envs/di-effect/bin/python',
    )

    assert 'updated-homePath' in result.changed
    tree = ET.parse(str(jdk_table))
    entry = tree.getroot().find("./component[@name='ProjectJdkTable']/jdk")
    assert entry is not None
    assert entry.find('homePath').get('value') == '$USER_HOME$/.conda/envs/di-effect/bin/python'
    additional = entry.find('additional')
    assert additional is not None
    assert additional.get('ASSOCIATED_PROJECT_PATH') is None
    assert additional.get('IS_UV') is None


def test_sync_canonical_pycharm_sdk_creates_entry_from_seed(monkeypatch, tmp_path: Path):
    config_root = tmp_path / 'pycharm'
    jdk_table = config_root / 'options' / 'jdk.table.xml'
    jdk_table.parent.mkdir(parents=True, exist_ok=True)
    jdk_table.write_text(
        """
<application>
  <component name="ProjectJdkTable">
    <jdk version="2">
      <name value="uv (demo)" />
      <type value="Python SDK" />
      <version value="Python 3.12.13" />
      <homePath value="$USER_HOME$/demo/.venv/bin/python" />
      <roots><classPath><root type="composite" /></classPath></roots>
      <additional IS_UV="true" UV_WORKING_DIR="$USER_HOME$/demo" />
    </jdk>
  </component>
</application>
""".strip()
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(module, 'load_host_env_contract', lambda root=None: _contract(tmp_path))
    monkeypatch.setattr(module, '_query_python_sdk_metadata', lambda _python: _metadata())

    result = module._sync_canonical_pycharm_sdk(  # noqa: SLF001
        root=tmp_path,
        check=False,
        pycharm_config_root=str(config_root),
        python_path='$USER_HOME$/.conda/envs/di-effect/bin/python',
    )

    assert 'created-sdk-entry' in result.changed
    tree = ET.parse(str(jdk_table))
    names = [
        entry.find('name').get('value')
        for entry in tree.getroot().findall("./component[@name='ProjectJdkTable']/jdk")
    ]
    assert 'Python 3.12 (di-effect)' in names


def test_sync_canonical_pycharm_sdk_check_reports_drift_without_writing(
    monkeypatch, tmp_path: Path
):
    config_root = tmp_path / 'pycharm'
    jdk_table = config_root / 'options' / 'jdk.table.xml'
    jdk_table.parent.mkdir(parents=True, exist_ok=True)
    original = (
        """
<application>
  <component name="ProjectJdkTable">
    <jdk version="2">
      <name value="Python 3.12 (di-effect)" />
      <type value="Python SDK" />
      <version value="Python 3.12.0" />
      <homePath value="$PROJECT_DIR$/broken/python" />
    </jdk>
  </component>
</application>
""".strip()
        + '\n'
    )
    jdk_table.write_text(original, encoding='utf-8')
    monkeypatch.setattr(module, 'load_host_env_contract', lambda root=None: _contract(tmp_path))
    monkeypatch.setattr(module, '_query_python_sdk_metadata', lambda _python: _metadata())

    result = module._sync_canonical_pycharm_sdk(  # noqa: SLF001
        root=tmp_path,
        check=True,
        pycharm_config_root=str(config_root),
        python_path='$USER_HOME$/.conda/envs/di-effect/bin/python',
    )

    assert result.issues
    assert jdk_table.read_text(encoding='utf-8') == original


def test_sync_canonical_pycharm_sdk_uses_package_host_env_owner_when_python_unspecified(
    monkeypatch,
    tmp_path: Path,
) -> None:
    config_root = tmp_path / 'pycharm'
    monkeypatch.setattr(module, 'load_host_env_contract', lambda root=None: _contract(tmp_path))
    monkeypatch.setattr(module, '_query_python_sdk_metadata', lambda _python: _metadata())
    calls = {'doctor': False, 'apply': False}

    def _unexpected_doctor(_root: Path):
        calls['doctor'] = True
        raise AssertionError('check=False must not use doctor_host_env')

    def _fake_apply(_root: Path):
        calls['apply'] = True
        return _status(tmp_path)

    monkeypatch.setattr(module, 'doctor_host_env', _unexpected_doctor)
    monkeypatch.setattr(module, 'apply_host_env', _fake_apply)

    result = module._sync_canonical_pycharm_sdk(  # noqa: SLF001
        root=tmp_path,
        check=False,
        pycharm_config_root=str(config_root),
        python_path='',
    )

    assert result.issues == ()
    assert calls == {'doctor': False, 'apply': True}
