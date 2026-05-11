"""Tests for spec deltas policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.openspec_spec.delta.policy as spec_deltas_policy
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert 'openspec/specs/' in spec_deltas_policy.SPEC_PREFIXES
    assert 'packages/' in spec_deltas_policy.CODE_PREFIXES
    assert 'docs/' in spec_deltas_policy.IGNORED_PREFIXES


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'spec_deltas.toml'
    write_toml_mapping(
        policy_path,
        {
            'paths': {
                'spec_prefixes': ['requirements'],
                'code_prefixes': ['src', 'lib/'],
                'ignored_prefixes': ['.cache', 'docs/'],
            }
        },
    )

    monkeypatch.setenv('DI_EFFECT_SPEC_DELTAS_POLICY_PATH', str(policy_path))
    module = importlib.reload(spec_deltas_policy)
    try:
        assert module.SPEC_PREFIXES == ('requirements/',)
        assert module.CODE_PREFIXES == ('src/', 'lib/')
        assert module.IGNORED_PREFIXES == ('.cache/', 'docs/')
    finally:
        monkeypatch.delenv('DI_EFFECT_SPEC_DELTAS_POLICY_PATH', raising=False)
        importlib.reload(module)
