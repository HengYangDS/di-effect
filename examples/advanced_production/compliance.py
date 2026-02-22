"""Stage 4 compliance + cost guardrails PoC (A-share)."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_dataeng.cost import CostProfile
from di_effect_dataeng.cost import build_cost_snapshot
from di_effect_dataeng.cost import estimate_run_cost
from di_effect_dataeng.cost import evaluate_budget
from di_effect_governance.access import AccessPolicy
from di_effect_governance.access import AccessRule
from di_effect_governance.access import evaluate_access
from di_effect_governance.assets import DataAssetRef
from di_effect_governance.audit import build_audit_event
from di_effect_governance.redaction import redact_from_metadata

# ============================================================================
# Config
# ============================================================================

Row = Dict[str, object]

# ============================================================================
# Public API
# ============================================================================


def build_stage4_compliance_payload() -> Dict[str, object]:
    """Build the stage 4 compliance payload with access, redaction, and cost checks."""
    metadata = {
        'catalog.tier': 'gold',
        'governance.classification': 'pii',
        'governance.region': 'cn-hk',
        'governance.redact_keys': ['id_card', 'account_id'],
        'workload.class': 'interactive',
    }
    rows = _sample_rows()
    redacted = redact_from_metadata(rows, metadata)

    asset = DataAssetRef(
        name='ds://mart/a_share/portfolio_pnl',
        owner='risk',
        tags=('pii',),
        metadata={'tier': 'gold'},
    )
    policy = AccessPolicy(
        allow=(
            AccessRule(
                True, roles=('platform',), tiers=('gold',), regions=('cn-hk',), reason='platform'
            ),
        ),
        deny=(
            AccessRule(
                False,
                roles=('analyst',),
                classifications=('pii',),
                regions=('cn-hk',),
                reason='pii_block',
            ),
        ),
        default_allow=False,
    )
    analyst = evaluate_access(policy, metadata=metadata, role='analyst', env='prod')
    platform = evaluate_access(policy, metadata=metadata, role='platform', env='prod')

    profile = CostProfile(cpu_per_s=0.01, memory_mb_per_s=0.001, row_cost=0.0001)
    cost = estimate_run_cost(
        duration_s=120.0, cpu=4.0, memory_mb=512.0, rows=len(rows), profile=profile
    )
    decision = evaluate_budget(cost, budget=10.0)
    cost_snapshot = build_cost_snapshot(
        cost=cost, budget=10.0, decision=decision, metadata={'tier': 'gold'}
    )
    audit_events = [
        build_audit_event(
            'access.check',
            actor='analyst',
            asset=asset,
            run_id='run-2026-01-04',
            metadata={'decision': analyst.allowed, 'reason': analyst.reason},
        ),
        build_audit_event(
            'access.check',
            actor='platform',
            asset=asset,
            run_id='run-2026-01-04',
            metadata={'decision': platform.allowed, 'reason': platform.reason},
        ),
        build_audit_event(
            'data.redact',
            actor='platform',
            asset=asset,
            run_id='run-2026-01-04',
            metadata={'keys': metadata.get('governance.redact_keys', [])},
        ),
        build_audit_event(
            'cost.budget',
            actor='platform',
            asset=asset,
            run_id='run-2026-01-04',
            metadata={'budget': 10.0, 'cost': cost, 'status': decision.status},
        ),
    ]

    return {
        'redacted_rows': redacted,
        'access': {
            'analyst': analyst.allowed,
            'platform': platform.allowed,
            'reason': analyst.reason,
        },
        'cost': cost_snapshot,
        'audit_events': audit_events,
    }


def build_stage4_compliance_payload_summary() -> Dict[str, object]:
    """Build the stage 4 compliance payload with the stage tag applied."""
    payload = build_stage4_compliance_payload()
    payload['stage'] = 'stage4'
    return payload


# ============================================================================
# Helpers
# ============================================================================


def _sample_rows() -> List[Row]:
    """Sample rows."""
    return [
        {
            'account_id': 'acc-001',
            'broker_id': 'broker-a',
            'id_card': '110101',
            'strategy_id': 'low_freq_01',
            'pnl': 1200.0,
        },
        {
            'account_id': 'acc-002',
            'broker_id': 'broker-b',
            'id_card': '220202',
            'strategy_id': 'low_freq_01',
            'pnl': -450.0,
        },
    ]


# ============================================================================
# Main
# ============================================================================


def main() -> int:
    payload = build_stage4_compliance_payload_summary()
    print('redacted_rows:', payload['redacted_rows'])
    print('access:', payload['access'])
    print('cost:', payload['cost'])
    print('audit_events:', payload['audit_events'])
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
