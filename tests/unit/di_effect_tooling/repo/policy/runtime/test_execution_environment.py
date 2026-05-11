"""Tests for policy runtime execution environment projection."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.model.step_identity.workflow.docs as policy_step_identity_docs
import di_effect_tooling.repo.policy.model.step_identity.workflow.python as policy_step_identity_python
import di_effect_tooling.repo.policy.runtime.execution.environment as module

# ============================================================================
# Tests
# ============================================================================


def test_build_policy_step_env_applies_fast_defaults_and_step_overrides() -> None:
    env = module.build_policy_step_env(
        {
            'label': 'Arbitrary display label',
            'step_id': policy_step_identity_python.STEP_ID_MYPY,
            'env': {'CUSTOM': '1'},
        },
        {'PYTHONPATH': 'repo', 'BASE': '1'},
        policy_mode='fast',
    )

    assert env['PYTHONPATH'] == 'repo'
    assert env['BASE'] == '1'
    assert env['DI_EFFECT_POLICY_MODE'] == 'fast'
    assert env['DI_EFFECT_MYPY_CACHE'] == '1'
    assert env['CUSTOM'] == '1'


def test_build_policy_step_env_clears_pythonpath_for_declared_step_ids() -> None:
    env = module.build_policy_step_env(
        {
            'label': 'Arbitrary display label',
            'step_id': policy_step_identity_docs.STEP_ID_DOCS_PIPELINE_SPECS,
        },
        {'PYTHONPATH': 'repo', 'BASE': '1'},
        policy_mode='local',
    )

    assert 'PYTHONPATH' not in env
    assert env['BASE'] == '1'
    assert env['DI_EFFECT_POLICY_MODE'] == 'local'
