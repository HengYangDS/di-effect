"""Tests for script private access policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import datetime
from datetime import timedelta
from datetime import timezone

import pytest

import di_effect_tooling.repo.script_private_access_policy as policy_module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert policy_module.SCRIPT_PRIVATE_ACCESS_EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert policy_module.SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST is True
    assert policy_module.SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS
    assert policy_module.SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS
    assert (
        policy_module.SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS[0].owner
        == 'architecture-committee'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'script_private_access.toml'
    expires_on = (datetime.now(timezone.utc).date() + timedelta(days=365)).isoformat()
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["scripts"]',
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
                    '  { pair = "scripts/alpha/service.py|scripts.beta._internal", '
                    'owner = "architecture-committee", reason = "Legacy private import during '
                    'module split.", expires_on = "' + expires_on + '" },'
                ),
                ']',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_SCRIPT_PRIVATE_ACCESS_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.SCRIPT_PRIVATE_ACCESS_SCAN_ROOTS == ('scripts',)
        assert module.SCRIPT_PRIVATE_ACCESS_FAIL_ON_STALE_ALLOWLIST is False
        assert module.SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIRS == (
            'scripts/alpha/service.py|scripts.beta._internal',
        )
        assert (
            module.SCRIPT_PRIVATE_ACCESS_ALLOWED_PAIR_EXCEPTIONS[0].reason
            == 'Legacy private import during module split.'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_SCRIPT_PRIVATE_ACCESS_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_pair_exception_inside_review_window(monkeypatch, tmp_path):
    policy_path = tmp_path / 'script_private_access.toml'
    expires_on = (datetime.now(timezone.utc).date() + timedelta(days=10)).isoformat()
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["scripts"]',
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
                    '  { pair = "scripts/alpha/service.py|scripts.beta._internal", '
                    'owner = "architecture-committee", reason = "Legacy private import during '
                    'module split.", expires_on = "' + expires_on + '" },'
                ),
                ']',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_SCRIPT_PRIVATE_ACCESS_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='review window'):
            importlib.reload(policy_module)
    finally:
        monkeypatch.delenv('DI_EFFECT_SCRIPT_PRIVATE_ACCESS_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
