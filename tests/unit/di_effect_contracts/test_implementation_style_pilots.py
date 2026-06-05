"""Tests for implementation style pilot contract records."""

from di_effect_contracts.repo.style.pilots import IMPLEMENTATION_STYLE_PILOT_SCHEMA_VERSION
from di_effect_contracts.repo.style.pilots import STYLE_PILOT_STATUS_TARGET_RECORDED
from di_effect_contracts.repo.style.pilots import STYLE_PILOT_SUPPORT_CLAIM
from di_effect_contracts.repo.style.pilots import build_implementation_style_pilot
from di_effect_contracts.repo.style.pilots import validate_implementation_style_pilot
from di_effect_contracts.repo.style.pilots import validate_implementation_style_pilots


def test_implementation_style_pilot_projects_schema_and_normalized_fields() -> None:
    pilot = build_implementation_style_pilot(
        pilot_id=' style-pilot.system.changed-scope-proof ',
        rail=' System ',
        subject_ref=' terminal.rail-a.changed-scope-proof ',
        owner_package='di-effect-tooling',
        owner_ref='di_effect_tooling.repo.runtime.changed_scope',
        declaration_refs=[' ProofGraph declaration '],
        artifact_envelope_refs=[' governance facts payload '],
        typed_ir_refs=[' ProofGraphIR '],
        effect_program_refs=[' proof-selection '],
        injected_handler_env_refs=[' repo-git-state-reader '],
        result_refs=[' changed-scope path tuple '],
        evidence_bundle_refs=[' proof graph packet '],
        chronicle_fact_refs=[' ChronicleFactIR.changed-scope-proof '],
        pure_core_refs=[' changed-scope normalization '],
        provider_handler_refs=[' git reader '],
        generated_projection_refs=[' agent proof card '],
        forbidden_coupling=[' git diff as authority '],
        deletion_test=' Pants can replace target selection behind the membrane. ',
        migration_status=' Target-Recorded ',
        support_claim=' Target-Pilot-Only ',
    )

    assert validate_implementation_style_pilot(pilot) == ()
    assert pilot.to_dict() == {
        'schema_version': IMPLEMENTATION_STYLE_PILOT_SCHEMA_VERSION,
        'pilot_id': 'style-pilot.system.changed-scope-proof',
        'rail': 'system',
        'subject_ref': 'terminal.rail-a.changed-scope-proof',
        'owner_package': 'di-effect-tooling',
        'owner_ref': 'di_effect_tooling.repo.runtime.changed_scope',
        'declaration_refs': ['ProofGraph declaration'],
        'artifact_envelope_refs': ['governance facts payload'],
        'typed_ir_refs': ['ProofGraphIR'],
        'effect_program_refs': ['proof-selection'],
        'injected_handler_env_refs': ['repo-git-state-reader'],
        'result_refs': ['changed-scope path tuple'],
        'evidence_bundle_refs': ['proof graph packet'],
        'chronicle_fact_refs': ['ChronicleFactIR.changed-scope-proof'],
        'pure_core_refs': ['changed-scope normalization'],
        'provider_handler_refs': ['git reader'],
        'generated_projection_refs': ['agent proof card'],
        'forbidden_coupling': ['git diff as authority'],
        'deletion_test': 'Pants can replace target selection behind the membrane.',
        'migration_status': STYLE_PILOT_STATUS_TARGET_RECORDED,
        'support_claim': STYLE_PILOT_SUPPORT_CLAIM,
    }


def test_implementation_style_pilot_validation_rejects_empty_and_unsupported_fields() -> None:
    pilot = build_implementation_style_pilot(
        pilot_id='style-pilot.bad',
        rail='vendor',
        subject_ref='',
        owner_package='',
        owner_ref='',
        deletion_test='',
        migration_status='complete',
        support_claim='current-support',
    )

    assert validate_implementation_style_pilot(pilot) == (
        'style-pilot.bad missing subject_ref',
        'style-pilot.bad missing owner_package',
        'style-pilot.bad missing owner_ref',
        'style-pilot.bad missing deletion_test',
        'style-pilot.bad missing declaration_refs',
        'style-pilot.bad missing artifact_envelope_refs',
        'style-pilot.bad missing typed_ir_refs',
        'style-pilot.bad missing effect_program_refs',
        'style-pilot.bad missing injected_handler_env_refs',
        'style-pilot.bad missing result_refs',
        'style-pilot.bad missing evidence_bundle_refs',
        'style-pilot.bad missing chronicle_fact_refs',
        'style-pilot.bad missing pure_core_refs',
        'style-pilot.bad missing provider_handler_refs',
        'style-pilot.bad missing generated_projection_refs',
        'style-pilot.bad missing forbidden_coupling',
        'style-pilot.bad uses unsupported rail: vendor',
        'style-pilot.bad uses unsupported migration status: complete',
        'style-pilot.bad support claim must be target-pilot-only',
    )


def test_implementation_style_pilots_validation_reports_missing_rails_and_ids() -> None:
    pilot = build_implementation_style_pilot(
        pilot_id='style-pilot.system.changed-scope-proof',
        rail='system',
        subject_ref='terminal.rail-a.changed-scope-proof',
        owner_package='di-effect-tooling',
        owner_ref='di_effect_tooling.repo.runtime.changed_scope',
        declaration_refs=('ProofGraph declaration',),
        artifact_envelope_refs=('governance facts payload',),
        typed_ir_refs=('ProofGraphIR',),
        effect_program_refs=('proof-selection',),
        injected_handler_env_refs=('repo-git-state-reader',),
        result_refs=('changed-scope path tuple',),
        evidence_bundle_refs=('proof graph packet',),
        chronicle_fact_refs=('ChronicleFactIR.changed-scope-proof',),
        pure_core_refs=('changed-scope normalization',),
        provider_handler_refs=('git reader',),
        generated_projection_refs=('agent proof card',),
        forbidden_coupling=('git diff as authority',),
        deletion_test='Pants can replace target selection behind the membrane.',
    )

    assert validate_implementation_style_pilots(
        (pilot,),
        required_pilot_ids=(
            'style-pilot.system.changed-scope-proof',
            'style-pilot.capability.pipeline-runtime-plan',
        ),
        required_rails=('system', 'capability'),
        missing_label='terminal implementation style pilots',
    ) == (
        'missing terminal implementation style pilots: '
        'style-pilot.capability.pipeline-runtime-plan',
        'terminal implementation style pilots must include the capability rail',
    )


def test_implementation_style_pilots_validation_reports_duplicate_ids() -> None:
    pilot = build_implementation_style_pilot(
        pilot_id='style-pilot.capability.pipeline-runtime-plan',
        rail='capability',
        subject_ref='terminal.rail-b.pipeline-runtime-plan',
        owner_package='di-effect-data',
        owner_ref='di_effect_data.pipeline.spec.core.PipelineSpec',
        declaration_refs=('PipelineSpec',),
        artifact_envelope_refs=('pipeline artifact envelope',),
        typed_ir_refs=('PipelineGraphIR',),
        effect_program_refs=('runtime plan compiler',),
        injected_handler_env_refs=('runtime context',),
        result_refs=('runtime plan',),
        evidence_bundle_refs=('quality evidence',),
        chronicle_fact_refs=('ChronicleFactIR.pipeline-runtime-plan',),
        pure_core_refs=('pipeline normalization',),
        provider_handler_refs=('seatunnel runner target',),
        generated_projection_refs=('openlineage event target',),
        forbidden_coupling=('scheduler DAG as authority',),
        deletion_test='Provider handlers can change without changing PipelineSpec.',
    )

    assert validate_implementation_style_pilots((pilot, pilot)) == (
        'duplicate implementation style pilot: style-pilot.capability.pipeline-runtime-plan',
    )
