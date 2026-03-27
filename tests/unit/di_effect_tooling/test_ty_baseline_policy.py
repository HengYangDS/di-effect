"""Tests for ty baseline policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.ty_baseline_policy as ty_baseline_policy

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert ty_baseline_policy.TY_BASELINE_DEFAULT_PATH == 'rules/lint/baselines/ty-baseline.json'
    assert (
        ty_baseline_policy.TY_BASELINE_ALLOW_INCREASE_ENV == 'DI_EFFECT_ALLOW_TY_BASELINE_INCREASE'
    )


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'ty_baseline.toml'
    policy_path.write_text(
        '\n'.join(
            [
                '[paths]',
                'baseline = "./artifacts/ty.json"',
                '',
                '[env]',
                'allow_increase = "DI_EFFECT_ALLOW_INCREASE_CUSTOM"',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    monkeypatch.setenv('DI_EFFECT_TY_BASELINE_POLICY_PATH', str(policy_path))
    module = importlib.reload(ty_baseline_policy)
    try:
        assert module.TY_BASELINE_DEFAULT_PATH == 'artifacts/ty.json'
        assert module.TY_BASELINE_ALLOW_INCREASE_ENV == 'DI_EFFECT_ALLOW_INCREASE_CUSTOM'
    finally:
        monkeypatch.delenv('DI_EFFECT_TY_BASELINE_POLICY_PATH', raising=False)
        importlib.reload(module)
