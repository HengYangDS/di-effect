"""Tests for the Tao-aligned convergence projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.autonomy.tao_convergence import TAO_ANCHORS
from di_effect_tooling.repo.autonomy.tao_convergence import TAO_CHAIN
from di_effect_tooling.repo.autonomy.tao_convergence import TAXONOMY_COORDINATE_AXES
from di_effect_tooling.repo.autonomy.tao_convergence import build_tao_convergence_payload
from di_effect_tooling.repo.autonomy.tao_convergence import tao_convergence_summary_line

# ============================================================================
# Private Helpers
# ============================================================================


def _readiness_payload(*, rail: str, slice_id: str, landed_status: str) -> dict:
    return {
        'schema_version': 'di-effect.transition-readiness-capsule.v1',
        'status': 'ready',
        'selected_slice': {
            'slice_id': slice_id,
            'rail': rail,
            'implementation_status': landed_status,
            'requires': ['proof'],
            'evidence_refs': ['openspec/specs/kernel/spec.md'],
        },
        'current_state': {
            'mutation_supported': False,
            'provider_execution_supported': False,
        },
    }


def _design_prep_queue() -> dict:
    return {
        'current_lts_actionable_count': 0,
        'disposition_counts': {'deferred_post_lts': 302},
    }


def _deferred_pack_payload() -> dict:
    return {
        'pack_count': 6,
        'deferred_post_lts_count': 302,
        'pack_ids': ['post-lts/docs-taxonomy-and-architecture'],
    }


def _promotion_readiness_payload() -> dict:
    return {
        'stage': 'publication',
        'promotion_ready': False,
        'blocking_gates': ['strict-readiness-checks-not-run'],
    }


def _promotion_proof_payload(*, fresh: bool = True) -> dict:
    return {
        'status': 'passed' if fresh else 'stale',
        'fresh': fresh,
        'promotion_ready': fresh,
        'proof_ref': 'var/artifacts/autonomy/promotion_readiness/latest.json',
        'evidence_refs': ['di-effect policy run --mode full'],
    }


# ============================================================================
# Tests
# ============================================================================


def test_tao_convergence_preserves_four_anchors_and_derived_grammar() -> None:
    payload = build_tao_convergence_payload(
        governance_readiness=_readiness_payload(
            rail='governance',
            slice_id='mutation-gate-promotion',
            landed_status='landed-current-lts-gated',
        ),
        capability_readiness=_readiness_payload(
            rail='capability',
            slice_id='capability-pack-generalization',
            landed_status='landed-current-lts-authoring-contract',
        ),
        design_prep_queue=_design_prep_queue(),
        design_prep_deferred_packs=_deferred_pack_payload(),
        promotion_readiness=_promotion_readiness_payload(),
        latest_promotion_proof=_promotion_proof_payload(),
    )

    assert [row['anchor'] for row in payload['anchors']] == list(TAO_ANCHORS)
    assert payload['chain'] == list(TAO_CHAIN)
    assert payload['derived_grammar']['openspec'] == 'transition lifecycle contract'
    assert payload['taxonomy_coordinate_model']['axes'] == list(TAXONOMY_COORDINATE_AXES)
    assert payload['policy']['read_only'] is True
    assert payload['policy']['executes_proofs'] is False


def test_tao_convergence_projects_subject_closure_and_gate_graph() -> None:
    payload = build_tao_convergence_payload(
        governance_readiness=_readiness_payload(
            rail='governance',
            slice_id='mutation-gate-promotion',
            landed_status='landed-current-lts-gated',
        ),
        capability_readiness=_readiness_payload(
            rail='capability',
            slice_id='capability-pack-generalization',
            landed_status='landed-current-lts-authoring-contract',
        ),
        design_prep_queue=_design_prep_queue(),
        design_prep_deferred_packs=_deferred_pack_payload(),
        promotion_readiness=_promotion_readiness_payload(),
        latest_promotion_proof=_promotion_proof_payload(),
    )
    closure = payload['subject_closure']
    rows = {row['subject_ref']: row for row in closure['rows']}

    assert closure['row_count'] == 4
    assert rows['mutation-gate-promotion']['subject_kind'] == 'governance-gate'
    assert rows['capability-pack-generalization']['rail'] == 'capability'
    assert rows['design-prep.deferred-post-lts']['lifecycle_stage'] == 'deferred-post-lts'
    assert rows['promotion.strict-publication']['evidence_state'] == 'fresh-proof-passed'
    assert payload['gate_graph']['source'] == 'promotion-readiness'
    assert 'policy-full' in payload['gate_graph']['gate_ids']
    assert payload['gate_graph']['full_policy_left_shifted'] is True


def test_tao_convergence_keeps_openspec_upgrade_deferred_and_residual_bounded() -> None:
    payload = build_tao_convergence_payload(
        governance_readiness=_readiness_payload(
            rail='governance',
            slice_id='mutation-gate-promotion',
            landed_status='landed-current-lts-gated',
        ),
        capability_readiness=_readiness_payload(
            rail='capability',
            slice_id='capability-pack-generalization',
            landed_status='landed-current-lts-authoring-contract',
        ),
        design_prep_queue=_design_prep_queue(),
        design_prep_deferred_packs=_deferred_pack_payload(),
        promotion_readiness=_promotion_readiness_payload(),
        latest_promotion_proof=_promotion_proof_payload(fresh=False),
    )

    assert payload['openspec_upgrade']['status'] == 'deferred-governed-evaluation'
    assert payload['openspec_upgrade']['current_lts_upgrade_claim'] is False
    assert payload['residual_evolution']['next_residual'] == 'refresh-promotion-proof'
    assert payload['residual_evolution']['autocontinue_allowed'] is True
    assert tao_convergence_summary_line(payload).startswith('tao_convergence: anchors=4')
