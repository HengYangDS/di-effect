"""Tests for structured transition mutation preflight gates."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping as MappingABC
from typing import Any
from typing import Mapping
from typing import Optional
from typing import cast

from di_effect_tooling.repo.transition_packs.profile_flow.mutation.preflight import (
    build_transition_mutation_preflight_payload,
)

# ============================================================================
# Test Data
# ============================================================================

JsonPayload = Mapping[str, Any]

# ============================================================================
# Private Helpers
# ============================================================================


def _json_payload(value: object) -> JsonPayload:
    assert isinstance(value, MappingABC)
    return cast(JsonPayload, value)


def _plan_payload(*, evidence: bool = True) -> Mapping[str, object]:
    evidence_refs = ['var/evidence/mutation'] if evidence else []
    return {
        'selected': {
            'profile_id': 'mutation-ready',
            'rail': 'governance',
            'pack_id': 'governance',
            'mode': 'advise',
            'evidence_sink_refs': evidence_refs,
        },
        'profile': {
            'proof_set_ids': ['mutation-proof'],
            'evidence_sink_refs': evidence_refs,
        },
        'plan': {
            'proof_set_ids': ['mutation-proof'],
        },
    }


def _membrane(*, ready: bool = True) -> Mapping[str, object]:
    return {
        'status': 'provider-enabled' if ready else 'provider-blocked',
        'provider_execution_supported': ready,
        'provider_persistence_supported': ready,
        'mutation_supported': ready,
        'rollback_supported': ready,
    }


def _execution(*, ready_membrane: bool = True) -> Mapping[str, object]:
    return {
        'effect_level': 'apply',
        'runtime_closure': 'local-filesystem',
        'provider_membrane': _membrane(ready=ready_membrane),
        'diagnostics': {
            'blocked_reasons': [],
        },
    }


def _ready_gate_kwargs() -> Mapping[str, object]:
    return {
        'coordination': {'status': 'safe', 'dirty': False},
        'peer_worktrees': {'all_clean': True},
        'rollback_gate': {'status': 'ready', 'rollback_refs': ['rollback.plan']},
        'proof_gate': {'status': 'ready', 'proof_refs': ['mutation-proof']},
        'evidence_gate': {
            'status': 'ready',
            'evidence_sink_refs': ['var/evidence/mutation'],
        },
        'target_scope': {'allowed': True, 'scope_id': 'repo.transition.mutation'},
    }


def _preflight(
    *,
    plan_payload: Optional[Mapping[str, object]] = None,
    execution: Optional[Mapping[str, object]] = None,
    **gate_overrides: object,
) -> JsonPayload:
    gate_kwargs = dict(_ready_gate_kwargs())
    gate_kwargs.update(gate_overrides)
    return _json_payload(
        build_transition_mutation_preflight_payload(
            plan_payload=plan_payload or _plan_payload(),
            execution=execution or _execution(),
            **gate_kwargs,
        )
    )


# ============================================================================
# Tests
# ============================================================================


def test_mutation_preflight_blocks_dirty_peer() -> None:
    payload = _preflight(peer_worktrees=[{'path': '/tmp/peer', 'dirty': True}])

    assert payload['status'] == 'blocked'
    assert payload['promotion_allowed'] is False
    assert 'dirty peer worktree: /tmp/peer' in payload['blockers']
    assert payload['gate_summary']['blocked_gate_ids'] == ['peer-worktrees']
    assert 'dirty peer worktree: /tmp/peer' in payload['gate_summary']['blocker_refs']


def test_mutation_preflight_blocks_missing_rollback_gate() -> None:
    payload = _preflight(rollback_gate=None)

    assert payload['status'] == 'blocked'
    assert 'rollback evidence gate missing' in payload['blockers']


def test_mutation_preflight_blocks_missing_evidence_sink_refs() -> None:
    payload = _preflight(
        plan_payload=_plan_payload(evidence=False),
        evidence_gate={'status': 'ready'},
    )

    assert payload['status'] == 'blocked'
    assert 'evidence sink refs missing' in payload['blockers']


def test_mutation_preflight_blocks_disallowed_target_scope() -> None:
    payload = _preflight(target_scope={'allowed': False, 'scope_id': 'outside-scope'})

    assert payload['status'] == 'blocked'
    assert 'target scope disallowed: outside-scope' in payload['blockers']


def test_mutation_preflight_allows_synthetic_happy_path_without_executing_mutation() -> None:
    payload = _preflight()

    assert payload['status'] == 'ready'
    assert payload['gate_status'] == 'ready'
    assert payload['promotion_allowed'] is True
    assert payload['mutation_supported'] is True
    assert payload['mutation_executed'] is False
    assert payload['blockers'] == []
    assert payload['gate_summary']['gate_count'] == 8
    assert payload['gate_summary']['ready_gate_count'] == 8
    assert payload['gate_summary']['blocked_gate_count'] == 0
    assert payload['promotion_contract']['status'] == 'ready'
    assert payload['promotion_contract']['promotion_allowed'] is True
    assert payload['promotion_contract']['mutation_execution_current_lts'] is False
    assert payload['promotion_contract']['pilot_mode'] == 'synthetic-preflight-only'
    assert payload['promotion_contract']['policy']['executes_mutation'] is False
    assert payload['gate_summary']['evidence_refs'] == [
        'rollback.plan',
        'mutation-proof',
        'var/evidence/mutation',
        'repo.transition.mutation',
    ]
    assert {row['gate_id'] for row in payload['readiness_gate']['gates']} == {
        'transition-plan',
        'coordination',
        'peer-worktrees',
        'rollback-evidence',
        'proof-refs',
        'evidence-sinks',
        'target-scope',
        'provider-membrane',
    }


def test_mutation_preflight_promotion_contract_fails_closed_on_blockers() -> None:
    payload = _preflight(rollback_gate=None)

    assert payload['status'] == 'blocked'
    assert payload['promotion_contract']['fail_closed'] is True
    assert payload['promotion_contract']['promotion_allowed'] is False
    assert payload['promotion_contract']['blocked_gate_ids'] == ['rollback-evidence']
    assert 'rollback evidence gate missing' in payload['promotion_contract']['blocker_refs']
