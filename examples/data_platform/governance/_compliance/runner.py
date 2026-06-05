"""Payload builders for the compliance guardrail example."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.runtime.cost import CostProfile
from di_effect_data.runtime.cost import build_cost_snapshot
from di_effect_data.runtime.cost import estimate_run_cost
from di_effect_data.runtime.cost import evaluate_budget
from di_effect_governance.catalog.assets import DataAssetRef
from di_effect_governance.policy.access import AccessPolicy
from di_effect_governance.policy.access import AccessRule
from di_effect_governance.policy.access import evaluate_access
from di_effect_governance.policy.audit import build_audit_event
from di_effect_governance.policy.redaction import redact_from_metadata
from examples.data_platform.governance._compliance.constants import ACCESS_ENV
from examples.data_platform.governance._compliance.constants import ACCESS_ROLE_ANALYST
from examples.data_platform.governance._compliance.constants import ACCESS_ROLE_PLATFORM
from examples.data_platform.governance._compliance.constants import ASSET_META_TIER
from examples.data_platform.governance._compliance.constants import ASSET_NAME
from examples.data_platform.governance._compliance.constants import ASSET_OWNER
from examples.data_platform.governance._compliance.constants import ASSET_TAGS
from examples.data_platform.governance._compliance.constants import CATALOG_TIER
from examples.data_platform.governance._compliance.constants import COST_BUDGET
from examples.data_platform.governance._compliance.constants import COST_CPU
from examples.data_platform.governance._compliance.constants import COST_CPU_PER_S
from examples.data_platform.governance._compliance.constants import COST_DURATION_S
from examples.data_platform.governance._compliance.constants import COST_MEMORY_MB
from examples.data_platform.governance._compliance.constants import COST_MEMORY_MB_PER_S
from examples.data_platform.governance._compliance.constants import COST_ROW_COST
from examples.data_platform.governance._compliance.constants import GOV_CLASSIFICATION
from examples.data_platform.governance._compliance.constants import GOV_REGION
from examples.data_platform.governance._compliance.constants import REDACT_KEYS
from examples.data_platform.governance._compliance.constants import RUN_ID
from examples.data_platform.governance._compliance.constants import WORKLOAD_CLASS
from examples.data_platform.governance._compliance.types import Row

# ============================================================================
# Public API
# ============================================================================


def build_compliance_guardrail_payload() -> dict[str, object]:
    """Build the compliance payload with access, redaction, and cost checks."""
    metadata = {
        'catalog.tier': CATALOG_TIER,
        'governance.classification': GOV_CLASSIFICATION,
        'governance.region': GOV_REGION,
        'governance.redact_keys': list(REDACT_KEYS),
        'workload.class': WORKLOAD_CLASS,
    }
    rows = _sample_rows()
    redacted = redact_from_metadata(rows, metadata)

    asset = DataAssetRef(
        name=ASSET_NAME,
        owner=ASSET_OWNER,
        tags=ASSET_TAGS,
        metadata={'tier': ASSET_META_TIER},
    )
    policy = AccessPolicy(
        allow=(
            AccessRule(
                True,
                roles=(ACCESS_ROLE_PLATFORM,),
                tiers=(CATALOG_TIER,),
                regions=(GOV_REGION,),
                reason='platform',
            ),
        ),
        deny=(
            AccessRule(
                False,
                roles=(ACCESS_ROLE_ANALYST,),
                classifications=(GOV_CLASSIFICATION,),
                regions=(GOV_REGION,),
                reason='pii_block',
            ),
        ),
        default_allow=False,
    )
    analyst = evaluate_access(policy, metadata=metadata, role=ACCESS_ROLE_ANALYST, env=ACCESS_ENV)
    platform = evaluate_access(policy, metadata=metadata, role=ACCESS_ROLE_PLATFORM, env=ACCESS_ENV)

    profile = CostProfile(
        cpu_per_s=COST_CPU_PER_S,
        memory_mb_per_s=COST_MEMORY_MB_PER_S,
        row_cost=COST_ROW_COST,
    )
    cost = estimate_run_cost(
        duration_s=COST_DURATION_S,
        cpu=COST_CPU,
        memory_mb=COST_MEMORY_MB,
        rows=len(rows),
        profile=profile,
    )
    decision = evaluate_budget(cost, budget=COST_BUDGET)
    cost_snapshot = build_cost_snapshot(
        cost=cost,
        budget=COST_BUDGET,
        decision=decision,
        metadata={'tier': CATALOG_TIER},
    )
    audit_events = [
        build_audit_event(
            'access.check',
            actor=ACCESS_ROLE_ANALYST,
            asset=asset,
            run_id=RUN_ID,
            metadata={'decision': analyst.allowed, 'reason': analyst.reason},
        ),
        build_audit_event(
            'access.check',
            actor=ACCESS_ROLE_PLATFORM,
            asset=asset,
            run_id=RUN_ID,
            metadata={'decision': platform.allowed, 'reason': platform.reason},
        ),
        build_audit_event(
            'data.redact',
            actor=ACCESS_ROLE_PLATFORM,
            asset=asset,
            run_id=RUN_ID,
            metadata={'keys': metadata.get('governance.redact_keys', [])},
        ),
        build_audit_event(
            'cost.budget',
            actor=ACCESS_ROLE_PLATFORM,
            asset=asset,
            run_id=RUN_ID,
            metadata={'budget': COST_BUDGET, 'cost': cost, 'status': decision.status},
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


def build_compliance_guardrail_payload_summary() -> dict[str, object]:
    """Build the compliance guardrail payload summary."""
    payload = build_compliance_guardrail_payload()
    payload['example_subject'] = 'compliance_guardrails'
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


def _sample_rows() -> list[Row]:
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
