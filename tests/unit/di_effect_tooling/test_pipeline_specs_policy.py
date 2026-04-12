"""Tests for pipeline specs policy helpers."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_tooling.repo.pipeline_specs_policy as pipeline_specs_policy
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_defaults_are_loaded():
    assert pipeline_specs_policy.PIPELINE_SPECS_VALIDATION_STRICT is True
    assert pipeline_specs_policy.PIPELINE_SPECS_VALIDATION_PROFILE == 'base'
    assert pipeline_specs_policy.PIPELINE_SPECS_BUILDERS


def test_policy_can_load_external_toml(monkeypatch, tmp_path):
    policy_path = tmp_path / 'pipeline_specs.toml'
    write_toml_mapping_text_file(
        policy_path,
        '\n'.join(
            [
                '[validation]',
                'strict = false',
                'profile = "custom"',
                'ignored_issue_keys = ["k1", "k2"]',
                '',
                '[[spec_builders]]',
                'label = "x"',
                'module = "examples.dsl_and_pipelines.pipeline"',
                'callable = "build_spec"',
                'mode = "no_args"',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_PIPELINE_SPECS_POLICY_PATH', str(policy_path))
    module = importlib.reload(pipeline_specs_policy)
    try:
        assert module.PIPELINE_SPECS_VALIDATION_STRICT is False
        assert module.PIPELINE_SPECS_VALIDATION_PROFILE == 'custom'
        assert module.PIPELINE_SPECS_IGNORED_ISSUE_KEYS == ('k1', 'k2')
        assert module.PIPELINE_SPECS_BUILDERS == (
            ('x', 'examples.dsl_and_pipelines.pipeline', 'build_spec', 'no_args'),
        )
    finally:
        monkeypatch.delenv('DI_EFFECT_PIPELINE_SPECS_POLICY_PATH', raising=False)
        importlib.reload(module)
