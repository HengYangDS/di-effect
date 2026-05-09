"""Tests for the action-profile contract check."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.cli.governance.policy.authority.action_profiles as module
from di_effect_tooling.repo.policy.contracts.action_profiles import ActionProfileContract
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture(autouse=True)
def _demo_command_spec(monkeypatch: pytest.MonkeyPatch) -> None:
    def _resolve(tool_id: str) -> object:
        modules = {
            'repo.demo': 'di_effect_tooling.repo.commands.run.demo',
            'repo.demo-main': 'di_effect_tooling.repo.commands.run.demo.main',
        }
        module_name = modules.get(tool_id)
        if module_name is None:
            return None
        return TestNamespace(module=module_name)

    monkeypatch.setattr(module, 'resolve_command_plane_command_spec_for_tool', _resolve)


@pytest.fixture(autouse=True)
def _profile_loader(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'load_action_profile', lambda _action_id: {})


# ============================================================================
# Private Helpers
# ============================================================================


def _row() -> ActionProfileContract:
    return ActionProfileContract(
        action_id='act:run_demo',
        surface='command:repo.demo',
        env_key='DEMO_PROFILE_PATH',
        repo_profile='.config/tooling/demo.toml',
        pkgdata_rel=('pkgdata', 'profiles', 'demo.toml'),
    )


def _demo_source(root: Path) -> Path:
    return (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'run'
        / 'demo.py'
    )


def _main_source(root: Path) -> Path:
    return (
        root
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'repo'
        / 'commands'
        / 'run'
        / 'demo'
        / 'main.py'
    )


def _canonical_profile_source() -> str:
    return (
        '\n'.join(
            [
                'from di_effect_tooling.repo.runtime.policy.profiles.action import load_action_profile',
                "_ACTION_PROFILE_ID = 'act:run_demo'",
                '_PROFILE = load_action_profile(_ACTION_PROFILE_ID)',
            ]
        )
        + '\n'
    )


def _patch_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, '_action_profile_contract_rows', lambda: (_row(),))


def _write_profile(root: Path) -> None:
    write_text_fixture(root / '.config' / 'tooling' / 'demo.toml', '[defaults]\n')


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_missing_canonical_loader(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(_demo_source(tmp_path), 'DEFAULT_SOURCE_PROVIDER = "gitlab"\n')
    _write_profile(tmp_path)
    _patch_rows(monkeypatch)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any('missing direct import for load_action_profile' in item for item in issues)
    assert any(
        'missing _PROFILE = load_action_profile(_ACTION_PROFILE_ID)' in item for item in issues
    )
    assert any(
        "ACTION_PROFILE_ID/_ACTION_PROFILE_ID must be 'act:run_demo'" in item for item in issues
    )


def test_collect_issues_flags_missing_repo_profile(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(_demo_source(tmp_path), _canonical_profile_source())
    _patch_rows(monkeypatch)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == ['command:repo.demo: missing repo override profile .config/tooling/demo.toml']


def test_collect_issues_passes_for_compliant_action_surface(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(_demo_source(tmp_path), _canonical_profile_source())
    _write_profile(tmp_path)
    _patch_rows(monkeypatch)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_accepts_adjacent_defaults_contract(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(
        _main_source(tmp_path),
        '\n'.join(
            [
                'from .defaults import DEFAULTS',
                '',
                'def main() -> int:',
                '    _ = DEFAULTS',
                '    return 0',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        _main_source(tmp_path).parent / 'defaults.py',
        _canonical_profile_source() + 'DEFAULTS = object()\n',
    )
    _write_profile(tmp_path)
    row = ActionProfileContract(
        action_id='act:run_demo',
        surface='command:repo.demo-main',
        env_key='DEMO_PROFILE_PATH',
        repo_profile='.config/tooling/demo.toml',
        pkgdata_rel=('pkgdata', 'profiles', 'demo.toml'),
    )
    monkeypatch.setattr(module, '_action_profile_contract_rows', lambda: (row,))

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_accepts_delegated_config_contract(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(
        _demo_source(tmp_path),
        '\n'.join(
            [
                'from pathlib import Path',
                'from di_effect_tooling.repo.runtime.entrypoints.bootstrap import bootstrap_entrypoint',
                'bootstrap_entrypoint(Path(__file__))',
                '',
                'def main() -> int:',
                '    from di_effect_tooling.demo.cli import main',
                '    return main()',
            ]
        )
        + '\n',
    )
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'demo'
        / 'cli.py',
        'from . import _config\n',
    )
    write_text_fixture(
        tmp_path
        / 'packages'
        / 'di-effect-tooling'
        / 'src'
        / 'di_effect_tooling'
        / 'demo'
        / '_config.py',
        _canonical_profile_source(),
    )
    _write_profile(tmp_path)
    _patch_rows(monkeypatch)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert issues == []


def test_collect_issues_flags_wrong_id_and_literal_loader_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    write_text_fixture(
        _demo_source(tmp_path),
        '\n'.join(
            [
                'from di_effect_tooling.repo.runtime.policy.profiles.action import load_action_profile',
                "_ACTION_PROFILE_ID = 'act:other'",
                "_PROFILE = load_action_profile('act:run_demo')",
            ]
        )
        + '\n',
    )
    _write_profile(tmp_path)
    _patch_rows(monkeypatch)

    issues = module._collect_issues(tmp_path)  # noqa: SLF001

    assert any(
        "ACTION_PROFILE_ID/_ACTION_PROFILE_ID must be 'act:run_demo'" in item for item in issues
    )
    assert any(
        'load_action_profile must reference one of _ACTION_PROFILE_ID, ACTION_PROFILE_ID' in item
        for item in issues
    )
