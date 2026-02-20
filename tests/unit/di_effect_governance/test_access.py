"""Tests for governance access helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_governance.access import AccessPolicy
from di_effect_governance.access import AccessRule
from di_effect_governance.access import evaluate_access
from di_effect_governance.access import resolve_access_context

# ============================================================================
# Tests
# ============================================================================


def test_access_policy_allow_and_deny():
    policy = AccessPolicy(
        allow=(AccessRule(True, roles=('platform',), tiers=('gold',), reason='platform'),),
        deny=(AccessRule(False, roles=('analyst',), classifications=('pii',), reason='pii_block'),),
        default_allow=False,
    )
    metadata = {
        'catalog.tier': 'gold',
        'governance.classification': 'pii',
    }
    denied = evaluate_access(policy, metadata=metadata, role='analyst', env='prod')
    assert denied.allowed is False
    assert denied.reason == 'pii_block'

    allowed = evaluate_access(policy, metadata=metadata, role='platform', env='prod')
    assert allowed.allowed is True
    assert allowed.reason == 'platform'


def test_resolve_access_context():
    context = resolve_access_context(
        {
            'catalog.tier': 'silver',
            'governance.classification': 'internal',
            'governance.region': 'cn-hk',
        }
    )
    assert context['tier'] == 'silver'
    assert context['classification'] == 'internal'
    assert context['region'] == 'cn-hk'


def test_access_policy_default_allow_and_reason():
    policy = AccessPolicy(default_allow=True)
    decision = policy.evaluate(role='user')
    assert decision.allowed is True
    assert decision.reason == 'default_allow'


def test_access_policy_rule_matching():
    policy = AccessPolicy(allow=(AccessRule(True, roles=('analyst',), envs=('prod',)),))
    decision = policy.evaluate(role='analyst', env='prod')
    assert decision.allowed is True


def test_access_policy_allow_default_reason():
    policy = AccessPolicy(allow=(AccessRule(True, roles=('analyst',)),))
    decision = policy.evaluate(role='analyst')
    assert decision.allowed is True
    assert decision.reason == 'allowed'


def test_access_policy_allow_rule_no_match_defaults():
    policy = AccessPolicy(allow=(AccessRule(True, roles=('analyst',)),))
    decision = policy.evaluate(role='guest')
    assert decision.allowed is False
    assert decision.reason == 'default_deny'


def test_access_rule_matching_requires_tier_and_env():
    rule = AccessRule(True, tiers=('gold',), envs=('prod',))
    assert (
        rule.matches(role=None, tier='silver', classification=None, region=None, env='prod')
        is False
    )
    assert (
        rule.matches(role=None, tier='gold', classification=None, region=None, env='dev') is False
    )


def test_access_policy_respects_region():
    policy = AccessPolicy(allow=(AccessRule(True, regions=('cn-hk',)),))
    decision = policy.evaluate(region='cn-hk')
    assert decision.allowed is True
    denied = policy.evaluate(region='us')
    assert denied.allowed is False


def test_resolve_access_context_requires_mapping():
    with pytest.raises(TypeError):
        resolve_access_context('bad')  # type: ignore[arg-type]
