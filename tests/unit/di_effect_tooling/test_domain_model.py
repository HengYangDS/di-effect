"""Tests for di_effect_tooling.domain_model."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.domain_model as domain_model

# ============================================================================
# Tests
# ============================================================================


def test_domain_model_contains_cross_package_boundaries() -> None:
    boundaries = domain_model.TOOLING_DOMAIN_BOUNDARIES
    assert boundaries['autonomy-orchestration']['owner_package'] == 'di-effect-orchestration'
    assert boundaries['temporal-namespace-governance']['owner_package'] == 'di-effect-governance'


def test_domain_owner_for_import() -> None:
    assert (
        domain_model.domain_owner_for_import('di_effect_orchestration.workers.temporal.contracts')
        == 'di-effect-orchestration'
    )
    assert (
        domain_model.domain_owner_for_import('di_effect_governance.runtime.temporal.namespace')
        == 'di-effect-governance'
    )
    assert (
        domain_model.domain_owner_for_import('di_effect_tooling.cli.runtime_support.entrypoint')
        == 'di-effect-tooling'
    )
