"""Tests for JSON rendering policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.json_rendering_policy as json_rendering_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert json_rendering_policy.JSON_RENDERING_SCAN_ROOTS == ('packages', 'scripts')
    assert json_rendering_policy.JSON_RENDERING_SCAN_SUFFIXES == ('.py',)
    assert json_rendering_policy.JSON_RENDERING_ALLOWED_PATHS == ()
    assert json_rendering_policy.JSON_RENDERING_FORBIDDEN_KEYWORD == 'ensure_ascii'
    assert json_rendering_policy.JSON_RENDERING_FORBIDDEN_BOOL is False


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'json_rendering.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'roots = ["./src"]',
                'suffixes = [".pyi"]',
                'allowed_paths = ["./scripts/demo.py"]',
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
        assert module.JSON_RENDERING_ALLOWED_PATHS == ('scripts/demo.py',)
        assert module.JSON_RENDERING_FORBIDDEN_KEYWORD == 'flag'
        assert module.JSON_RENDERING_FORBIDDEN_BOOL is True
    finally:
        monkeypatch.delenv('DI_EFFECT_JSON_RENDERING_POLICY_PATH', raising=False)
        importlib.reload(module)
