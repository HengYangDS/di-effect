"""Tests for transition runtime contracts."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Mapping as MappingABC
from typing import Any
from typing import cast

import pytest

from di_effect_contracts.repo.transitions.runtime.artifacts import build_transition_artifact
from di_effect_contracts.repo.transitions.runtime.artifacts import coerce_transition_artifacts
from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    CAPABILITY_COMPOSITION_GRAPH_SCHEMA_VERSION,
)
from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    CAPABILITY_PACK_CONTRACT_SCHEMA_VERSION,
)
from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    CAPABILITY_RUNTIME_PLAN_REGISTRY_SCHEMA_VERSION,
)
from di_effect_contracts.repo.transitions.runtime.context.capability_packs import (
    build_capability_pack_contract,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import (
    apply_transition_runtime_context,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import (
    build_transition_pack_manifest,
)
from di_effect_contracts.repo.transitions.runtime.context.profiles import build_transition_profile
from di_effect_contracts.repo.transitions.runtime.context.profiles import coerce_transition_profile
from di_effect_contracts.repo.transitions.runtime.context.workcells import build_transition_workcell
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_mode,
)
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_status,
)
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.plans import build_transition_plan
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run

# ============================================================================
# Test Data
# ============================================================================

JsonPayload = Mapping[str, Any]

# ============================================================================
# Private Helpers
# ============================================================================


def _json_payload(value: object) -> JsonPayload:
    assert isinstance(value, MappingABC)
    return cast('JsonPayload', value)


# ============================================================================
# Tests
# ============================================================================


def test_transition_artifact_derives_id_and_normalizes_refs() -> None:
    artifact = build_transition_artifact(
        kind=' IR ',
        subject_refs=[' repo.kernel ', 'repo.kernel'],
        source_refs='packages/demo.py, docs/demo.md',
        normalized_hash='sha256:abc',
        compiler_id=' compiler ',
        projection_refs=[' var/projection.json '],
        metadata={'role': 'compiled'},
    )

    assert artifact.artifact_id == 'artifact.ir.sha256:abc'
    assert artifact.kind == 'ir'
    assert artifact.subject_refs == ('repo.kernel',)
    assert artifact.source_refs == ('packages/demo.py', 'docs/demo.md')
    assert artifact.compiler_id == 'compiler'
    assert artifact.projection_refs == ('var/projection.json',)
    assert artifact.metadata.to_dict() == {'role': 'compiled'}


def test_transition_plan_derives_id_and_coerces_artifacts() -> None:
    plan = build_transition_plan(
        transition_contract={
            'stage': 'RUN',
            'subject_ids': ['repo.kernel'],
            'proof_set_ids': ['unit'],
        },
        mode='Advise',
        profile_id=' project.default ',
        pack_id=' governance ',
        artifacts=[
            {
                'kind': 'contract',
                'source_digest': 'digest1',
                'source_refs': ['openspec/change'],
            }
        ],
        proof_set_ids='unit, policy',
    )

    assert plan.plan_id == 'plan.transition.run.repo.kernel.advise'
    assert plan.mode == 'advise'
    assert plan.status == 'planned'
    assert plan.profile_id == 'project.default'
    assert plan.pack_id == 'governance'
    assert plan.transition_contract.to_dict() == {
        'stage': 'run',
        'subject_ids': ['repo.kernel'],
        'proof_set_ids': ['unit'],
    }
    assert plan.artifacts[0].artifact_id == 'artifact.contract.digest1'
    assert plan.proof_set_ids == ('unit', 'policy')


def test_transition_run_and_outcome_default_evidence_for_chronicle_projection() -> None:
    plan = build_transition_plan(
        transition_contract={'id': 'transition.plan.repo.kernel'},
        mode='observe',
    )
    evidence = build_evidence_bundle(
        transition_id='transition.plan.repo.kernel',
        proof_set_ids=['unit'],
        artifact_refs=['artifact.contract.digest1'],
        evidence_refs=['var/evidence/unit.json'],
        replay_commands=['./di-effect test run --fast tests/unit/demo.py'],
        summary='proof passed',
    )
    run = build_transition_run(
        plan=plan,
        status='succeeded',
        backend_refs=['pytest'],
        evidence_bundle=evidence,
        started_at='2026-05-15T00:00:00Z',
        finished_at='2026-05-15T00:00:01Z',
    )
    outcome = build_transition_outcome(
        run=run,
        status='succeeded',
        chronicle_event={'event': 'transition.accepted'},
        notes=' accepted ',
    )

    assert evidence.bundle_id == 'evidence.transition.plan.repo.kernel.unit'
    assert run.run_id == 'run.plan.transition.plan.repo.kernel.observe'
    assert run.backend_refs == ('pytest',)
    assert outcome.evidence_bundle == evidence
    assert outcome.chronicle_event.to_dict() == {'event': 'transition.accepted'}
    assert outcome.notes == 'accepted'


def test_transition_runtime_rejects_unknown_mode_and_status() -> None:
    with pytest.raises(ValueError, match='unsupported transition run mode'):
        normalize_transition_runtime_mode('mutate')

    with pytest.raises(ValueError, match='unsupported transition runtime status'):
        normalize_transition_runtime_status('done', default='planned')


def test_coerce_transition_artifacts_requires_sequence_or_artifact() -> None:
    assert coerce_transition_artifacts(None) == ()

    with pytest.raises(TypeError, match='transition artifacts must be a sequence'):
        coerce_transition_artifacts({'kind': 'contract'})


def test_transition_profile_and_pack_manifest_apply_runtime_context() -> None:
    plan = build_transition_plan(
        transition_contract={
            'stage': 'compile',
            'subject_ids': ['pipeline.pipe'],
        },
        proof_set_ids=['unit'],
        metadata={'source': 'base'},
    )
    profile = build_transition_profile(
        profile_id='local.quant',
        rail='Capability',
        pack_id='data-pipeline',
        mode='advise',
        root_refs=['/repo'],
        subject_refs=['pipeline.pipe'],
        proof_set_ids=['profile-proof'],
        command_refs=['di-effect data run'],
        evidence_sink_refs=['local'],
        allowed_interventions=['Advise'],
    )
    pack = build_transition_pack_manifest(
        pack_id='data-pipeline',
        rail='capability',
        subject_kinds=['pipeline'],
        contract_ids=['pipeline-ir'],
        owner_surfaces=['packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py'],
        entrypoint_refs=['di_effect_data.pipeline.plan.compiler.compile_pipeline'],
        effect_levels=['dry-run', 'advise'],
        proof_set_ids=['pack-proof'],
        evidence_sink_refs=['pack-evidence'],
    )

    resolved = apply_transition_runtime_context(plan, profile=profile, pack_manifest=pack)

    assert resolved.plan_id == 'plan.transition.compile.pipeline.pipe.advise'
    assert resolved.mode == 'advise'
    assert resolved.profile_id == 'local.quant'
    assert resolved.pack_id == 'data-pipeline'
    assert resolved.proof_set_ids == ('unit', 'profile-proof', 'pack-proof')
    assert resolved.metadata.to_dict()['source'] == 'base'
    assert resolved.metadata.to_dict()['profile.rail'] == 'capability'
    assert resolved.metadata.to_dict()['profile.pack_id'] == 'data-pipeline'
    assert resolved.metadata.to_dict()['profile.allowed_interventions'] == ('advise',)
    assert resolved.metadata.to_dict()['pack.contract_ids'] == ('pipeline-ir',)
    assert resolved.metadata.to_dict()['pack.effect_levels'] == ('dry-run', 'advise')
    assert resolved.metadata.to_dict()['pack.evidence_sink_refs'] == ('pack-evidence',)
    assert pack.to_dict()['evidence_sink_refs'] == ['pack-evidence']
    assert pack.to_dict()['supported_modes'] == []
    assert pack.to_dict()['effect_levels'] == ['dry-run', 'advise']


def test_capability_pack_contract_projects_authoring_boundary() -> None:
    pack = build_transition_pack_manifest(
        pack_id='data-pipeline',
        rail='capability',
        subject_kinds=['pipeline'],
        contract_ids=['pipeline-ir'],
        owner_surfaces=['packages/di-effect-data/src/di_effect_data/pipeline/spec/core.py'],
        entrypoint_refs=['di_effect_data.pipeline.plan.compiler.compile_pipeline'],
        supported_modes=['observe', 'advise'],
        unsupported_actions=['provider_execution', 'mutation'],
        effect_levels=['dry-run', 'advise', 'apply'],
        required_profile_fields=['profile_id', 'subject_refs'],
        optional_profile_fields=['proof_set_ids', 'evidence_sink_refs'],
        proof_set_ids=['pipeline-proof'],
        evidence_sink_refs=['var/evidence/pipeline'],
        metadata={'capability.kind': 'data-pipeline'},
    )

    contract = build_capability_pack_contract(pack)
    payload = contract.to_dict()

    assert payload['schema_version'] == CAPABILITY_PACK_CONTRACT_SCHEMA_VERSION
    assert payload['scope'] == 'current-lts-capability-authoring-contract'
    assert payload['contract_id'] == 'capability-pack-contract.data-pipeline'
    assert payload['status'] == 'current-lts-local-closure'
    assert payload['runtime_plan_boundary'] == 'provider-neutral-transition-plan'
    assert payload['authoring_contract']['required_profile_fields'] == [
        'profile_id',
        'subject_refs',
    ]
    assert payload['authoring_contract']['subject_kinds'] == ['pipeline']
    assert payload['authoring_contract']['proof_set_ids'] == ['pipeline-proof']
    assert payload['authoring_contract']['evidence_sink_refs'] == ['var/evidence/pipeline']
    assert payload['authoring_contract']['runtime_plan_lowering_refs'] == [
        'provider-neutral-transition-plan'
    ]
    assert payload['authoring_flow']['stages'] == [
        'declare',
        'compose',
        'validate',
        'evidence',
        'lower-runtime-plan',
    ]
    assert payload['authoring_flow']['composition_refs'] == [
        'di_effect_contracts.repo.transitions.runtime.context.profiles.TransitionPackManifest',
        'di_effect_contracts.repo.transitions.runtime.context.profiles.TransitionProfile',
    ]
    assert payload['authoring_flow']['validation_refs'] == [
        'di-effect repo transition profile-check',
        'di-effect repo transition readiness --capsule --rail capability',
    ]
    assert payload['runtime_plan_registry']['schema_version'] == (
        CAPABILITY_RUNTIME_PLAN_REGISTRY_SCHEMA_VERSION
    )
    assert payload['runtime_plan_registry']['lowering_refs'] == ['provider-neutral-transition-plan']
    assert payload['runtime_plan_registry']['target_backend_execution_supported'] is False
    assert payload['composition_graph']['schema_version'] == (
        CAPABILITY_COMPOSITION_GRAPH_SCHEMA_VERSION
    )
    assert payload['composition_graph']['current_lts_composable'] is True
    assert payload['composition_graph']['target_backend_execution_supported'] is False
    assert 'runtime-plan -> downstream-boundary' in payload['composition_graph']['edges']
    assert payload['owned_semantics']['entrypoint_refs'] == [
        'di_effect_data.pipeline.plan.compiler.compile_pipeline'
    ]
    assert payload['unsupported_actions'] == ['provider_execution', 'mutation']
    assert 'target-data-engine' in payload['downstream_boundaries']
    assert payload['metadata']['support.epoch'] == 'python-312'
    assert payload['metadata']['capability.kind'] == 'data-pipeline'


def test_capability_pack_contract_rejects_governance_pack() -> None:
    pack = build_transition_pack_manifest(
        pack_id='governance',
        rail='governance',
    )

    with pytest.raises(ValueError, match='requires capability rail'):
        build_capability_pack_contract(pack)


def test_transition_profile_coercion_accepts_mapping_rows() -> None:
    profile = coerce_transition_profile(
        {
            'id': 'repo.default',
            'rail': 'governance',
            'pack_id': 'governance',
            'mode': 'observe',
            'allowed_interventions': 'observe, advise',
            'metadata': {'owner': 'unit'},
        }
    )

    assert profile.profile_id == 'repo.default'
    assert profile.pack_id == 'governance'
    assert profile.allowed_interventions == ('observe', 'advise')
    assert profile.metadata.to_dict() == {'owner': 'unit'}


def test_transition_profile_coercion_accepts_metadata_pack_id() -> None:
    profile = coerce_transition_profile(
        {
            'id': 'repo.default',
            'rail': 'governance',
            'metadata': {'pack.id': 'governance'},
        }
    )

    assert profile.pack_id == 'governance'


def test_transition_workcell_projects_plan_run_outcome_semantics() -> None:
    plan = build_transition_plan(
        transition_contract={
            'stage': 'compile',
            'subject_ids': ['pipeline.quant'],
            'contract_ids': ['pipeline-ir'],
        },
        mode='advise',
        profile_id='quant.local',
        pack_id='data-pipeline',
        proof_set_ids=['unit'],
        metadata={'profile.rail': 'capability'},
    )
    run = build_transition_run(
        plan=plan,
        status='succeeded',
        metadata={'proof.executed': True, 'mutation.executed': False},
    )
    outcome = build_transition_outcome(
        run=run,
        status='succeeded',
        chronicle_event={'event': 'transition.local.apply'},
        metadata={
            'scanner.refs': ('state://snapshot',),
            'advice.refs': ('advice://actionable',),
            'evidence.refs': ('evidence://bundle',),
        },
    )

    workcell = _json_payload(
        build_transition_workcell(
            plan=plan,
            run=run,
            outcome=outcome,
            execution={
                'effect_level': 'apply',
                'runtime_closure': 'local-filesystem',
                'side_effects': {'will_provider': False},
            },
        )
    )

    assert workcell['schema_version'] == 'di-effect.transition-workcell.v1'
    assert workcell['rail'] == 'capability'
    assert workcell['pack_id'] == 'data-pipeline'
    assert workcell['profile_id'] == 'quant.local'
    assert workcell['subject_refs'] == ['pipeline.quant']
    assert workcell['contract_refs'] == ['pipeline-ir']
    assert workcell['state_refs'] == ['state://snapshot']
    assert workcell['advice_refs'] == ['advice://actionable']
    assert workcell['semantics']['state_did_scan'] is True
    assert workcell['semantics']['advice_did_run'] is True
    assert workcell['semantics']['proof_did_run'] is True
    assert workcell['semantics']['evidence_did_write'] is True
    assert workcell['semantics']['provider_execution_supported'] is False
    assert workcell['semantics']['mutation_did_run'] is False
