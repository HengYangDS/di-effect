"""Tests for optional dependencies policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.quality.optional_dependencies as optional_dependencies_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded() -> None:
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_SOURCE_HINTS == (
        'optional(',
        'require_optional(',
    )
    assert optional_dependencies_policy.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {
        'di-effect-core': ('immutables',)
    }


def test_policy_can_load_external_toml(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    policy_path = tmp_path / 'optional_dependencies.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[scan]',
                'source_hints = ["optional(", "require_optional("]',
                '',
                '[[ignore_unused]]',
                'package = "pkg-a"',
                'deps = ["dep1", "dep2"]',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', str(policy_path))
    module = importlib.reload(optional_dependencies_policy)
    try:
        assert module.OPTIONAL_DEPENDENCIES_IGNORE_UNUSED == {'pkg-a': ('dep1', 'dep2')}
        assert module.OPTIONAL_DEPENDENCIES_SOURCE_HINTS == (
            'optional(',
            'require_optional(',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_OPTIONAL_DEPENDENCIES_POLICY_PATH', raising=False)
        importlib.reload(module)
