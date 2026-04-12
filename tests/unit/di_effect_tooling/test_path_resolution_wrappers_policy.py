"""Tests for path-resolution wrapper policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import datetime
from datetime import timedelta
from datetime import timezone

import pytest

import di_effect_tooling.repo.path_resolution_wrappers_policy as policy_module
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert policy_module.PATH_RESOLUTION_WRAPPER_EXCEPTION_REVIEW_WINDOW_DAYS == 30
    assert policy_module.PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST is True
    assert policy_module.PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS == ()
    assert policy_module.PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS == ()


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'path_resolution_wrappers.toml'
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
                'resolver_function_names = ["resolve_repo_path"]',
                'fail_on_stale_allowlist = false',
                'allowed_wrappers = [',
                (
                    '  { wrapper = "scripts/demo.py:_resolve_path", '
                    'owner = "architecture-committee", reason = "Temporary passthrough while '
                    'resolver callers are being simplified.", expires_on = "' + expires_on + '" },'
                ),
                ']',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH', str(policy_path))
    module = importlib.reload(policy_module)
    try:
        assert module.PATH_RESOLUTION_WRAPPER_RESOLVER_NAMES == ('resolve_repo_path',)
        assert module.PATH_RESOLUTION_WRAPPER_FAIL_ON_STALE_ALLOWLIST is False
        assert module.PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPERS == ('scripts/demo.py:_resolve_path',)
        assert (
            module.PATH_RESOLUTION_WRAPPER_ALLOWED_WRAPPER_EXCEPTIONS[0].reason
            == 'Temporary passthrough while resolver callers are being simplified.'
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH', raising=False)
        importlib.reload(module)


def test_policy_rejects_wrapper_exception_inside_review_window(monkeypatch, tmp_path):
    policy_path = tmp_path / 'path_resolution_wrappers.toml'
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
                'resolver_function_names = ["resolve_repo_path"]',
                'fail_on_stale_allowlist = false',
                'allowed_wrappers = [',
                (
                    '  { wrapper = "scripts/demo.py:_resolve_path", '
                    'owner = "architecture-committee", reason = "Temporary passthrough while '
                    'resolver callers are being simplified.", expires_on = "' + expires_on + '" },'
                ),
                ']',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH', str(policy_path))
    try:
        with pytest.raises(ValueError, match='review window'):
            importlib.reload(policy_module)
    finally:
        monkeypatch.delenv('DI_EFFECT_PATH_RESOLUTION_WRAPPER_POLICY_PATH', raising=False)
        importlib.reload(policy_module)
