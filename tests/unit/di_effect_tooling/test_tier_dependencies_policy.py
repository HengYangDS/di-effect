"""Tests for tier dependency policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

from di_effect_tooling.repo import tier_dependencies_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert tier_dependencies_policy.TIER_DEPENDENCIES_PLAN_CANDIDATES
    assert (
        'di-effect-core'
        == tier_dependencies_policy.TIER_DEPENDENCIES_TOKEN_MAP['core']
    )
    assert 'di-effect-core' in tier_dependencies_policy.TIER_DEPENDENCIES_FOUNDATION_ALLOWED


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'tier_dependencies.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[plan]',
                'candidates = ["./docs/custom_plan.md"]',
                '',
                '[rules]',
                'core_forbidden_dependencies = ["attrs", "pyrsistent"]',
                '',
                '[token_map]',
                'core = "di-effect-core"',
                '',
                '[[foundation_allowed]]',
                'package = "di-effect-core"',
                'dependencies = ["di-effect-compat"]',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH', str(policy_path))
    module = importlib.reload(tier_dependencies_policy)
    try:
        assert module.TIER_DEPENDENCIES_PLAN_CANDIDATES == ('docs/custom_plan.md',)
        assert module.TIER_DEPENDENCIES_CORE_FORBIDDEN_DEPS == ('attrs', 'pyrsistent')
        assert module.TIER_DEPENDENCIES_TOKEN_MAP['core'] == 'di-effect-core'
        assert module.TIER_DEPENDENCIES_FOUNDATION_ALLOWED['di-effect-core'] == (
            'di-effect-compat',
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_TIER_DEPENDENCIES_POLICY_PATH', raising=False)
        importlib.reload(module)
