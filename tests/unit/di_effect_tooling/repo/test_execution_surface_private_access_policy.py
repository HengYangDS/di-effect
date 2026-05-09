"""Tests for execution-surface private access policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.command_surfaces.execution_surface_private_access as policy_module
from di_effect_tooling.repo.layout.githooks import GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert policy_module.EXECUTION_SURFACE_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert policy_module.EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST is True
    assert (
        policy_module.EXECUTION_SURFACE_PRIVATE_ACCESS_EXTENSIONLESS_PATHS
        == GITHOOK_EXTENSIONLESS_ENTRYPOINT_STRINGS
    )
    assert policy_module.EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS
    assert policy_module.EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS
    assert (
        policy_module.EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS[0].owner
        == 'architecture-committee'
    )


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'execution_surface_private_access.toml'
    expires_on = (datetime.now(timezone.utc).date() + timedelta(days=365)).isoformat()
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["packages"]',
                'suffixes = [".py"]',
                'exclude_paths = []',
                '',
                '[governance]',
                'review_window_days = 30',
                '',
                '[rules]',
                'fail_on_stale_allowlist = false',
                'allowed_pairs = [',
                (
                    '  { pair = "packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/service.py|di_effect_tooling.repo.commands.beta._internal", '
                    'owner = "architecture-committee", reason = "Historical private import during '
                    'module split.", expires_on = "' + expires_on + '" },'
                ),
                ']',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.EXECUTION_SURFACE_PRIVATE_ACCESS_SCAN_ROOTS == ('packages',)
        assert module.EXECUTION_SURFACE_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST is False
        assert module.EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIRS == (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/service.py|di_effect_tooling.repo.commands.beta._internal',
        )
        assert (
            module.EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS[0].reason
            == 'Historical private import during module split.'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_pair_exception_inside_review_window(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    policy_path = tmp_path / 'execution_surface_private_access.toml'
    expires_on = (datetime.now(timezone.utc).date() + timedelta(days=10)).isoformat()
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["packages"]',
                'suffixes = [".py"]',
                'exclude_paths = []',
                '',
                '[governance]',
                'review_window_days = 30',
                '',
                '[rules]',
                'fail_on_stale_allowlist = false',
                'allowed_pairs = [',
                (
                    '  { pair = "packages/di-effect-tooling/src/di_effect_tooling/repo/commands/alpha/service.py|di_effect_tooling.repo.commands.beta._internal", '
                    'owner = "architecture-committee", reason = "Historical private import during '
                    'module split.", expires_on = "' + expires_on + '" },'
                ),
                ']',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='review window'):
            module = importlib.reload(policy_module)
            module.EXECUTION_SURFACE_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS
    finally:
        monkeypatch.delenv('DI_EFFECT_EXECUTION_SURFACE_PRIVATE_ACCESS_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
