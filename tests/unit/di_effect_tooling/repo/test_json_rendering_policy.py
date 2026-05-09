"""Tests for JSON rendering policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.rendering._json.policy as json_rendering_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert json_rendering_policy.JSON_RENDERING_SCAN_ROOTS == ('packages',)
    assert json_rendering_policy.JSON_RENDERING_SCAN_SUFFIXES == ('.py',)
    assert json_rendering_policy.JSON_RENDERING_ALLOWED_PATHS == ()
    assert json_rendering_policy.JSON_RENDERING_FORBIDDEN_KEYWORD == 'ensure_ascii'
    assert json_rendering_policy.JSON_RENDERING_FORBIDDEN_BOOL is False


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'json_rendering.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["./src"]',
                'suffixes = [".pyi"]',
                'allowed_paths = ["./packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py"]',
                '',
                '[rule]',
                'keyword = "flag"',
                'forbidden_bool = true',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_JSON_RENDERING_POLICY_PATH', str(policy_path))
    module = importlib.reload(json_rendering_policy)
    try:
        assert module.JSON_RENDERING_SCAN_ROOTS == ('src',)
        assert module.JSON_RENDERING_SCAN_SUFFIXES == ('.pyi',)
        assert module.JSON_RENDERING_ALLOWED_PATHS == (
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/demo.py',
        )
        assert module.JSON_RENDERING_FORBIDDEN_KEYWORD == 'flag'
        assert module.JSON_RENDERING_FORBIDDEN_BOOL is True
    finally:
        monkeypatch.delenv('DI_EFFECT_JSON_RENDERING_POLICY_PATH', raising=False)
        importlib.reload(module)
