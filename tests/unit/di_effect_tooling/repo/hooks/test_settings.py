"""Tests for canonical hook operator settings."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.hooks.settings.hints import hook_hint
from di_effect_tooling.repo.hooks.settings.model import HOOKS_ENV
from di_effect_tooling.repo.hooks.settings.reading import read_hook_settings

# ============================================================================
# Tests
# ============================================================================


def test_read_hook_settings_normalizes_supported_segments() -> None:
    settings = read_hook_settings(
        {
            HOOKS_ENV: ('runtime=HOST; commit=full-root, push=strict/branch, legacy=branch'),
        }
    )

    assert settings.values == {
        'runtime': 'host',
        'commit': 'full-root',
        'push': 'strict/branch',
    }
    assert settings.runtime == 'host'
    assert settings.pre_commit_proof == 'full-root'
    assert settings.pre_push_mode == 'strict/branch'
    assert settings.pre_push_proof == 'strict'
    assert settings.pre_push_branch_bypassed is True
    assert settings.pre_push_skip_requested is False


def test_read_hook_settings_keeps_invalid_supported_values_but_uses_defaults() -> None:
    settings = read_hook_settings(
        {
            HOOKS_ENV: 'runtime=invalid,commit=wide,push=deep,unknown=1',
        }
    )

    assert settings.values == {
        'runtime': 'invalid',
        'commit': 'wide',
        'push': 'deep',
    }
    assert settings.runtime == 'auto'
    assert settings.pre_commit_proof == 'fast'
    assert settings.pre_push_mode == 'standard'
    assert settings.pre_push_proof == 'standard'


def test_read_hook_settings_resolves_skip_mode() -> None:
    settings = read_hook_settings({HOOKS_ENV: 'push=skip'})

    assert settings.pre_push_mode == 'skip'
    assert settings.pre_push_proof == 'standard'
    assert settings.pre_push_branch_bypassed is False
    assert settings.pre_push_skip_requested is True


def test_hook_hint_uses_single_operator_env() -> None:
    assert hook_hint('push', 'strict') == "DI_EFFECT_HOOKS='push=strict'"
