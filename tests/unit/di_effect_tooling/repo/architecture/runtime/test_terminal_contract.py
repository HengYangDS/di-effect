"""Tests for terminal architecture contract helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import TYPE_CHECKING
from typing import cast

from attrs import evolve

from di_effect_contracts.repo.data.platform_roles import DATA_PLATFORM_ROLE_SCHEMA_VERSION
from di_effect_contracts.repo.data.platform_roles import validate_data_platform_role_records
from di_effect_contracts.repo.ir.families import IR_FAMILY_SCHEMA_VERSION
from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION,
)
from di_effect_contracts.repo.providers.frameworks import FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION
from di_effect_contracts.repo.providers.frameworks import SUPPORT_STATUS_CURRENT_LTS
from di_effect_contracts.repo.style.audits import IMPLEMENTATION_STYLE_AUDIT_SCHEMA_VERSION
from di_effect_contracts.repo.style.examples import DI_EFFECT_IMPLEMENTATION_FLOW
from di_effect_contracts.repo.style.examples import IMPLEMENTATION_STYLE_EXAMPLE_SCHEMA_VERSION
from di_effect_contracts.repo.style.examples import STYLE_EXAMPLE_SUPPORT_CLAIM
from di_effect_contracts.repo.style.examples import ImplementationStyleExample
from di_effect_contracts.repo.style.examples import validate_implementation_style_examples
from di_effect_contracts.repo.style.gates import IMPLEMENTATION_STYLE_GATE_SCHEMA_VERSION
from di_effect_contracts.repo.style.gates import STYLE_GATE_SUPPORT_CLAIM
from di_effect_contracts.repo.style.gates import ImplementationStyleGate
from di_effect_contracts.repo.style.gates import validate_implementation_style_gates
from di_effect_contracts.repo.style.pilots import IMPLEMENTATION_STYLE_PILOT_SCHEMA_VERSION
from di_effect_contracts.repo.style.pilots import STYLE_PILOT_STATUS_TARGET_RECORDED
from di_effect_contracts.repo.style.pilots import STYLE_PILOT_SUPPORT_CLAIM
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_SCHEMA_VERSION
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_SUPPORT_CLAIM
from di_effect_contracts.repo.subjects.cards import SubjectCard
from di_effect_contracts.repo.subjects.cards import validate_subject_cards
from di_effect_tooling.repo.architecture.runtime.terminal.data_platform.roles import (
    REQUIRED_TERMINAL_DATA_PLATFORM_MECHANISMS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.data_platform.roles import (
    REQUIRED_TERMINAL_DATA_PLATFORM_ROLES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.data_platform.roles import (
    terminal_data_platform_roles,
)
from di_effect_tooling.repo.architecture.runtime.terminal.hot_path_proof_pack import (
    REQUIRED_TERMINAL_HOT_PATH_PROOF_PACKS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.hot_path_proof_pack import (
    terminal_hot_path_proof_packs,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_audits import (
    REQUIRED_TERMINAL_STYLE_AUDITS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_audits import (
    REQUIRED_TERMINAL_STYLE_SURFACES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_audits import terminal_style_audits
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    REQUIRED_TERMINAL_STYLE_EXAMPLE_RAILS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    REQUIRED_TERMINAL_STYLE_EXAMPLE_SURFACES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    REQUIRED_TERMINAL_STYLE_EXAMPLES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_examples import (
    terminal_style_examples,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_gates import (
    REQUIRED_TERMINAL_STYLE_GATE_SURFACES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_gates import (
    REQUIRED_TERMINAL_STYLE_GATES,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_gates import terminal_style_gates
from di_effect_tooling.repo.architecture.runtime.terminal.style_pilots import (
    REQUIRED_TERMINAL_STYLE_PILOT_RAILS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_pilots import (
    REQUIRED_TERMINAL_STYLE_PILOTS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.style_pilots import terminal_style_pilots
from di_effect_tooling.repo.architecture.runtime.terminal.subject_cards import (
    REQUIRED_TERMINAL_SUBJECT_CARD_KINDS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.subject_cards import (
    REQUIRED_TERMINAL_SUBJECT_CARDS,
)
from di_effect_tooling.repo.architecture.runtime.terminal.subject_cards import (
    terminal_subject_cards,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TerminalArchitectureContract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    collect_terminal_framework_overclaim_issues,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    terminal_architecture_contract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_architecture_contract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_hot_path_proof_packs,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_role_membranes,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_style_audits,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_style_pilots,
)
from di_effect_tooling.repo.architecture.runtime.terminal_ir_taxonomy import (
    REQUIRED_TERMINAL_IR_FAMILIES,
)
from di_effect_tooling.repo.architecture.runtime.terminal_ir_taxonomy import terminal_ir_families
from di_effect_tooling.repo.architecture.runtime.terminal_role_membranes import (
    REQUIRED_TERMINAL_ROLE_MEMBRANES,
)
from di_effect_tooling.repo.architecture.runtime.terminal_role_membranes import (
    terminal_role_membranes,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

# ============================================================================
# Private Helpers
# ============================================================================


def _validate_terminal_style_examples(
    examples: tuple[ImplementationStyleExample, ...],
) -> tuple[str, ...]:
    return validate_implementation_style_examples(
        examples,
        required_example_ids=REQUIRED_TERMINAL_STYLE_EXAMPLES,
        required_surface_kinds=REQUIRED_TERMINAL_STYLE_EXAMPLE_SURFACES,
        required_rails=REQUIRED_TERMINAL_STYLE_EXAMPLE_RAILS,
        missing_label='terminal implementation style examples',
    )


def _validate_terminal_style_gates(
    gates: tuple[ImplementationStyleGate, ...],
) -> tuple[str, ...]:
    return validate_implementation_style_gates(
        gates,
        required_gate_ids=REQUIRED_TERMINAL_STYLE_GATES,
        required_surface_kinds=REQUIRED_TERMINAL_STYLE_GATE_SURFACES,
        missing_label='terminal implementation style gates',
    )


def _validate_terminal_subject_cards(
    cards: tuple[SubjectCard, ...],
) -> tuple[str, ...]:
    return validate_subject_cards(
        cards,
        required_subject_ids=REQUIRED_TERMINAL_SUBJECT_CARDS,
        required_subject_kinds=REQUIRED_TERMINAL_SUBJECT_CARD_KINDS,
        missing_label='terminal subject cards',
    )


# ============================================================================
# Tests
# ============================================================================


def test_terminal_architecture_contract_projects_required_taxonomy_and_membranes() -> None:
    contract = terminal_architecture_contract()

    assert validate_terminal_architecture_contract(contract) == ()
    payload = contract.to_dict()
    assert payload['schema_version'] == TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION
    assert payload['support_claim'] == 'target-contract-only'
    assert payload['public_flow'] == ['Declare', 'Compile', 'Run', 'Prove', 'Evolve']
    assert payload['implementation_flow'] == [
        'Declaration',
        'ArtifactEnvelope',
        'TypedIR',
        'EffectProgram',
        'InjectedHandlerEnv',
        'Result',
        'EvidenceBundle',
        'ChronicleFact',
    ]

    subject_rows = cast('list[Mapping[str, object]]', payload['subject_cards'])
    subject_ids = {row['subject_id'] for row in subject_rows}
    assert set(REQUIRED_TERMINAL_SUBJECT_CARDS) <= subject_ids
    subject_kinds = {row['subject_kind'] for row in subject_rows}
    assert set(REQUIRED_TERMINAL_SUBJECT_CARD_KINDS) <= subject_kinds
    for subject_card in subject_rows:
        assert subject_card['schema_version'] == SUBJECT_CARD_SCHEMA_VERSION
        assert subject_card['support_claim'] == SUBJECT_CARD_SUPPORT_CLAIM
        assert subject_card['owner_package']
        assert subject_card['owner_surface']
        assert subject_card['contract_refs']
        assert subject_card['allowed_root_refs']
        assert subject_card['ir_family_refs']
        assert subject_card['artifact_refs']
        assert subject_card['proof_closure_refs']
        assert subject_card['proof_command_refs']
        assert subject_card['evidence_refs']
        assert subject_card['chronicle_refs']
        assert subject_card['forbidden_context_refs']
        assert subject_card['token_budget_note']

    ir_rows = cast('list[Mapping[str, object]]', payload['ir_families'])
    family_ids = {row['family_id'] for row in ir_rows}
    assert set(REQUIRED_TERMINAL_IR_FAMILIES) <= family_ids
    rails = {row['rail'] for row in ir_rows}
    assert {'system', 'capability'} <= rails
    for family in ir_rows:
        assert family['schema_version'] == IR_FAMILY_SCHEMA_VERSION
        assert family['owns']
        assert family['allowed_backends']
        assert family['forbidden_ownership']

    membrane_rows = cast('list[Mapping[str, object]]', payload['role_membranes'])
    membrane_ids = {row['membrane_id'] for row in membrane_rows}
    assert set(REQUIRED_TERMINAL_ROLE_MEMBRANES) <= membrane_ids
    for membrane in membrane_rows:
        assert membrane['schema_version'] == FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION
        assert membrane['support_status'] == 'target-design'
        assert membrane['domain'] != 'global'
        assert membrane['canonical_inputs']
        assert membrane['runtime_outputs']
        assert membrane['proof_obligations']
        assert membrane['forbidden_ownership']
        assert membrane['deletion_test']
        assert membrane['agent_budget_note']
        assert membrane['performance_note']

    style_rows = cast('list[Mapping[str, object]]', payload['style_audits'])
    style_ids = {row['audit_id'] for row in style_rows}
    assert set(REQUIRED_TERMINAL_STYLE_AUDITS) <= style_ids
    style_surfaces = {row['surface_kind'] for row in style_rows}
    assert set(REQUIRED_TERMINAL_STYLE_SURFACES) <= style_surfaces
    for audit in style_rows:
        assert audit['schema_version'] == IMPLEMENTATION_STYLE_AUDIT_SCHEMA_VERSION
        assert audit['current_risk']
        assert audit['terminal_rewrite']
        assert audit['pure_core_candidates']
        assert audit['effect_program_candidates']
        assert audit['provider_handler_candidates']
        assert audit['generated_projection_candidates']
        assert audit['local_mechanism_deletion_candidates']
        assert audit['proof_closure']
        assert audit['forbidden_coupling']

    example_rows = cast('list[Mapping[str, object]]', payload['style_examples'])
    example_ids = {row['example_id'] for row in example_rows}
    assert set(REQUIRED_TERMINAL_STYLE_EXAMPLES) <= example_ids
    example_rails = {row['rail'] for row in example_rows}
    assert set(REQUIRED_TERMINAL_STYLE_EXAMPLE_RAILS) <= example_rails
    example_surfaces = {row['surface_kind'] for row in example_rows}
    assert set(REQUIRED_TERMINAL_STYLE_EXAMPLE_SURFACES) <= example_surfaces
    for example in example_rows:
        assert example['schema_version'] == IMPLEMENTATION_STYLE_EXAMPLE_SCHEMA_VERSION
        assert example['implementation_flow'] == list(DI_EFFECT_IMPLEMENTATION_FLOW)
        assert example['support_claim'] == STYLE_EXAMPLE_SUPPORT_CLAIM
        assert example['declaration_ref']
        assert example['artifact_envelope_ref']
        assert example['typed_ir_ref']
        assert example['effect_program_ref']
        assert example['injected_handler_env_ref']
        assert example['result_ref']
        assert example['evidence_bundle_ref']
        assert example['chronicle_fact_ref']
        assert example['allowed_edge_refs']
        assert example['forbidden_patterns']
        assert example['proof_refs']
        assert example['deletion_test']

    gate_rows = cast('list[Mapping[str, object]]', payload['style_gates'])
    gate_ids = {row['gate_id'] for row in gate_rows}
    assert set(REQUIRED_TERMINAL_STYLE_GATES) <= gate_ids
    gate_surfaces = {row['surface_kind'] for row in gate_rows}
    assert set(REQUIRED_TERMINAL_STYLE_GATE_SURFACES) <= gate_surfaces
    for gate in gate_rows:
        assert gate['schema_version'] == IMPLEMENTATION_STYLE_GATE_SCHEMA_VERSION
        assert gate['support_claim'] == STYLE_GATE_SUPPORT_CLAIM
        assert gate['example_refs']
        assert gate['allowed_edge_refs']
        assert gate['forbidden_pattern_refs']
        assert gate['enforcement_refs']
        assert gate['proof_tool_refs']
        assert gate['negative_fixture_refs']
        assert gate['deletion_test']

    pilot_rows = cast('list[Mapping[str, object]]', payload['style_pilots'])
    pilot_ids = {row['pilot_id'] for row in pilot_rows}
    assert set(REQUIRED_TERMINAL_STYLE_PILOTS) <= pilot_ids
    pilot_rails = {row['rail'] for row in pilot_rows}
    assert set(REQUIRED_TERMINAL_STYLE_PILOT_RAILS) <= pilot_rails
    for pilot in pilot_rows:
        assert pilot['schema_version'] == IMPLEMENTATION_STYLE_PILOT_SCHEMA_VERSION
        assert pilot['migration_status'] == STYLE_PILOT_STATUS_TARGET_RECORDED
        assert pilot['support_claim'] == STYLE_PILOT_SUPPORT_CLAIM
        assert pilot['declaration_refs']
        assert pilot['artifact_envelope_refs']
        assert pilot['typed_ir_refs']
        assert pilot['effect_program_refs']
        assert pilot['injected_handler_env_refs']
        assert pilot['result_refs']
        assert pilot['evidence_bundle_refs']
        assert pilot['chronicle_fact_refs']
        assert pilot['pure_core_refs']
        assert pilot['provider_handler_refs']
        assert pilot['generated_projection_refs']
        assert pilot['forbidden_coupling']
        assert pilot['deletion_test']

    data_role_rows = cast('list[Mapping[str, object]]', payload['data_platform_roles'])
    data_role_ids = {row['role_id'] for row in data_role_rows}
    assert set(REQUIRED_TERMINAL_DATA_PLATFORM_ROLES) <= data_role_ids
    for data_role in data_role_rows:
        assert data_role['schema_version'] == DATA_PLATFORM_ROLE_SCHEMA_VERSION
        assert data_role['support_stage'] != 'current-support'
        assert data_role['semantic_authority_refs']
        assert data_role['ir_refs']
        assert data_role['authority_refs']
        assert data_role['allowed_outputs']
        assert data_role['forbidden_ownership']
        assert data_role['proof_gates']
        assert data_role['rejected_simplifications']
        assert data_role['fallback_path']
        assert data_role['warm_alternate']
        assert data_role['cold_exit_substrate']
        assert data_role['agent_budget_note']
        assert data_role['performance_note']

    proof_rows = cast('list[Mapping[str, object]]', payload['hot_path_proof_packs'])
    proof_ids = {row['proof_pack_id'] for row in proof_rows}
    assert set(REQUIRED_TERMINAL_HOT_PATH_PROOF_PACKS) <= proof_ids
    for proof_pack in proof_rows:
        assert proof_pack['schema_version'] == NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION
        assert proof_pack['support_claim'] == 'target-proof-only'
        assert proof_pack['alpha_consumer_count'] == 32
        assert proof_pack['poc_refs']
        assert proof_pack['representative_shapes']
        assert proof_pack['benchmark_observations']
        assert proof_pack['carrier_decisions']
        assert proof_pack['publication_contract']
        publication_contract = cast('Mapping[str, object]', proof_pack['publication_contract'])
        assert publication_contract['consumer_observations']
        assert publication_contract['carrier_candidate_evaluations']
        assert proof_pack['envelope']
        assert proof_pack['unsupported_runtime_claims']
        assert proof_pack['conclusions']


def test_terminal_role_membrane_validation_rejects_current_support_without_evidence() -> None:
    membrane = evolve(
        terminal_role_membranes()[0],
        support_status=SUPPORT_STATUS_CURRENT_LTS,
        promotion_evidence_refs=(),
    )
    missing_ids = sorted(set(REQUIRED_TERMINAL_ROLE_MEMBRANES) - {membrane.membrane_id})

    assert validate_terminal_role_membranes((membrane,)) == (
        f'missing terminal role membranes: {",".join(missing_ids)}',
        'membrane.proof.pants current-lts support requires promotion evidence refs',
    )


def test_terminal_data_platform_roles_cover_modern_ir_and_lakehouse_mechanisms() -> None:
    roles = terminal_data_platform_roles()
    role_by_id = {role.role_id: role for role in roles}
    mechanisms = {role.mechanism.lower().replace('_', '-').replace(' ', '-') for role in roles}

    assert (
        validate_data_platform_role_records(
            roles,
            required_role_ids=REQUIRED_TERMINAL_DATA_PLATFORM_ROLES,
            required_mechanisms=REQUIRED_TERMINAL_DATA_PLATFORM_MECHANISMS,
            missing_label='terminal data-platform roles',
        )
        == ()
    )
    assert set(REQUIRED_TERMINAL_DATA_PLATFORM_ROLES) <= set(role_by_id)
    assert set(REQUIRED_TERMINAL_DATA_PLATFORM_MECHANISMS) <= mechanisms
    assert all(role.support_stage != 'current-support' for role in roles)
    assert 'query-ir' in role_by_id['role.query.ibis-authoring'].ir_refs
    assert 'carrier-publication-ir' in role_by_id['role.carrier.arrow-abi'].ir_refs
    assert 'pyarrow-package-as-carrier-authority' in (
        role_by_id['role.carrier.pyarrow-binding'].rejected_simplifications
    )
    assert 'table-format-as-dataset-truth' in (
        role_by_id['role.table.iceberg-lakehouse'].rejected_simplifications
    )
    assert 'delta-as-lakehouse-authority' in (
        role_by_id['role.table.delta-compatibility'].rejected_simplifications
    )
    assert 'zarr-as-strict-memmap-replacement' in (
        role_by_id['role.array.zarr-durable'].rejected_simplifications
    )
    assert 'lance-as-feature-store-authority' in (
        role_by_id['role.table.lance-vector-artifact'].rejected_simplifications
    )
    assert 'naked-memmap-as-target-architecture' in (
        role_by_id['role.hotpath.numpy-memmap-publication'].rejected_simplifications
    )


def test_terminal_architecture_validation_rejects_missing_ir_family() -> None:
    base = terminal_architecture_contract()
    contract = TerminalArchitectureContract(
        ir_families=tuple(
            family for family in base.ir_families if family.family_id != 'native-hot-path-ir'
        ),
        role_membranes=base.role_membranes,
    )

    assert validate_terminal_architecture_contract(contract) == (
        'missing terminal IR families: native-hot-path-ir',
    )


def test_terminal_ir_taxonomy_covers_full_bp034_query_and_capability_band() -> None:
    families = {family.family_id: family for family in terminal_ir_families()}

    assert set(REQUIRED_TERMINAL_IR_FAMILIES) == set(families)
    assert len(families) == 25
    assert families['policy-ir'].rail == 'system'
    assert families['query-ir'].rail == 'capability'
    assert families['training-ir'].rail == 'capability'
    assert families['backtest-ir'].rail == 'capability'
    assert families['portfolio-risk-ir'].rail == 'capability'
    assert families['service-boundary-ir'].rail == 'capability'

    query_backends = set(families['query-ir'].allowed_backends)
    assert {
        'ibis',
        'substrait',
        'sqlglot',
        'duckdb',
        'datafusion',
        'dolphindb-sql-script',
    } <= query_backends
    assert 'universal-query-ir-as-all-ir' in families['query-ir'].forbidden_ownership
    assert all(
        'ibis' not in family.allowed_backends
        for family in families.values()
        if family.family_id != 'query-ir'
    )


def test_terminal_subject_card_records_cover_bp034_agentic_surfaces() -> None:
    cards = {card.subject_id: card for card in terminal_subject_cards()}
    families = {family.family_id for family in terminal_ir_families()}

    assert _validate_terminal_subject_cards(tuple(cards.values())) == ()
    assert set(REQUIRED_TERMINAL_SUBJECT_CARDS) == set(cards)
    assert len(cards) == 8
    assert {
        'package',
        'docs',
        'dataset',
        'feature',
        'model',
        'backtest',
        'service',
        'hot_projection',
    } == {card.subject_kind for card in cards.values()}
    assert {'system', 'shared', 'capability'} == {card.rail for card in cards.values()}
    assert all(set(card.ir_family_refs) <= families for card in cards.values())
    assert all(card.owner_surface for card in cards.values())
    assert all(card.contract_refs for card in cards.values())
    assert all(card.allowed_root_refs for card in cards.values())
    assert all(card.proof_closure_refs for card in cards.values())
    assert all(card.proof_command_refs for card in cards.values())
    assert all(card.support_claim == 'target-subject-card-only' for card in cards.values())
    assert (
        'bulk-design-prep-copy'
        in cards['subject.docs.terminal-architecture-blueprint'].forbidden_context_refs
    )
    assert (
        'warehouse-table-as-only-truth'
        in cards['subject.dataset.quant-market-data'].forbidden_context_refs
    )
    assert (
        'raw-file-convention'
        in cards['subject.hot-projection.alpha-matrix-publication'].forbidden_context_refs
    )


def test_terminal_role_membrane_registry_covers_bp034_framework_anchors() -> None:
    membranes = {membrane.membrane_id: membrane for membrane in terminal_role_membranes()}

    assert set(REQUIRED_TERMINAL_ROLE_MEMBRANES) == set(membranes)
    assert len(membranes) == 19
    assert {
        'pants',
        'dagger',
        'temporal',
        'seatunnel',
        'dolphindb',
        'openmetadata',
        'openlineage',
        'opentelemetry',
        'arrow',
        'parquet',
        'zarr',
        'icechunk',
        'polars',
        'duckdb',
        'datafusion',
        'ibis',
        'sqlglot',
        'substrait',
        'rust',
    } == {membrane.framework for membrane in membranes.values()}
    assert all(membrane.support_status == 'target-design' for membrane in membranes.values())
    assert all(membrane.deletion_test for membrane in membranes.values())
    assert all(membrane.performance_note for membrane in membranes.values())
    assert membranes['membrane.query.ibis'].role_kind == 'front_end'
    assert membranes['membrane.query.substrait'].role_kind == 'compiler_target'


def test_terminal_style_audit_records_cover_bp034_migration_surfaces() -> None:
    audits = {audit.audit_id: audit for audit in terminal_style_audits()}

    assert set(REQUIRED_TERMINAL_STYLE_AUDITS) == set(audits)
    assert len(audits) == 6
    assert {
        'cli',
        'runner',
        'service',
        'policy',
        'adapter',
        'data_pipeline',
    } == {audit.surface_kind for audit in audits.values()}
    assert audits['style.cli.command-surfaces'].rail == 'system'
    assert audits['style.data-pipelines.ir-lowering'].rail == 'capability'
    assert all(audit.pure_core_candidates for audit in audits.values())
    assert all(audit.effect_program_candidates for audit in audits.values())
    assert all(audit.provider_handler_candidates for audit in audits.values())
    assert all(audit.local_mechanism_deletion_candidates for audit in audits.values())
    assert 'provider-config-owns-dataset-meaning' in (
        audits['style.data-pipelines.ir-lowering'].forbidden_coupling
    )


def test_terminal_style_example_records_cover_phase3_guide_surfaces() -> None:
    examples = {example.example_id: example for example in terminal_style_examples()}

    assert _validate_terminal_style_examples(tuple(examples.values())) == ()
    assert set(REQUIRED_TERMINAL_STYLE_EXAMPLES) == set(examples)
    assert len(examples) == 3
    assert {
        'cli',
        'adapter',
        'data_pipeline',
    } == {example.surface_kind for example in examples.values()}
    assert {
        'system',
        'shared',
        'capability',
    } == {example.rail for example in examples.values()}
    assert all(
        example.implementation_flow == DI_EFFECT_IMPLEMENTATION_FLOW
        for example in examples.values()
    )
    assert (
        'parser-callback-owns-domain-semantics'
        in examples['style-example.cli.declaration-shell'].forbidden_patterns
    )
    assert (
        'provider-object-crosses-neutral-port'
        in examples['style-example.adapter.provider-membrane'].forbidden_patterns
    )
    assert (
        'scheduler-dag-as-authority'
        in examples['style-example.data-pipeline.runtime-plan'].forbidden_patterns
    )
    assert all(example.support_claim == 'style-guide-example-only' for example in examples.values())


def test_terminal_style_gate_records_cover_phase3_policy_boundaries() -> None:
    gates = {gate.gate_id: gate for gate in terminal_style_gates()}
    examples = {example.example_id: example for example in terminal_style_examples()}

    assert _validate_terminal_style_gates(tuple(gates.values())) == ()
    assert set(REQUIRED_TERMINAL_STYLE_GATES) == set(gates)
    assert len(gates) == 3
    assert {
        'cli',
        'adapter',
        'data_pipeline',
    } == {gate.surface_kind for gate in gates.values()}
    for gate in gates.values():
        assert set(gate.example_refs) <= set(examples)
        example_patterns = {
            pattern
            for example_id in gate.example_refs
            for pattern in examples[example_id].forbidden_patterns
        }
        assert set(gate.forbidden_pattern_refs) == example_patterns
    assert (
        'di-effect repo check cli framework'
        in gates['style-gate.cli.parser-shell-semantics'].enforcement_refs
    )
    assert (
        'di-effect repo check boundaries execution'
        in gates['style-gate.adapter.provider-membrane-semantics'].enforcement_refs
    )
    assert all(gate.support_claim == 'target-policy-gate-only' for gate in gates.values())


def test_terminal_style_pilot_records_cover_first_rail_subjects() -> None:
    pilots = {pilot.pilot_id: pilot for pilot in terminal_style_pilots()}

    assert validate_terminal_style_pilots(tuple(pilots.values())) == ()
    assert set(REQUIRED_TERMINAL_STYLE_PILOTS) == set(pilots)
    assert len(pilots) == 2
    assert pilots['style-pilot.system.changed-scope-proof'].rail == 'system'
    assert pilots['style-pilot.capability.pipeline-runtime-plan'].rail == 'capability'
    assert 'ProofGraphIR' in pilots['style-pilot.system.changed-scope-proof'].typed_ir_refs
    assert 'ExecutionIR' in pilots['style-pilot.capability.pipeline-runtime-plan'].typed_ir_refs
    assert (
        'pants-target-graph-owns-subject-semantics'
        in pilots['style-pilot.system.changed-scope-proof'].forbidden_coupling
    )
    assert (
        'provider-config-owns-dataset-meaning'
        in pilots['style-pilot.capability.pipeline-runtime-plan'].forbidden_coupling
    )
    assert all(pilot.support_claim == 'target-pilot-only' for pilot in pilots.values())
    assert all(pilot.migration_status == 'target-recorded' for pilot in pilots.values())


def test_terminal_hot_path_proof_pack_preserves_carrier_role_split() -> None:
    proof_pack = terminal_hot_path_proof_packs()[0]

    assert validate_terminal_hot_path_proof_packs((proof_pack,)) == ()
    assert proof_pack.proof_pack_id == 'native-hot-path.alpha-publication-role-split'
    assert proof_pack.alpha_consumer_count == 32
    assert proof_pack.unsupported_runtime_claims.to_dict() == {
        'provider_execution': False,
        'target_backend_execution': False,
        'rust_hot_path_runtime': False,
        'zarr_as_strict_memmap_replacement': False,
        'arrow_or_safetensors_as_mutable_ndarray_authority': False,
        'benchmark_as_production_sla': False,
    }

    carrier_roles = {row.carrier_id: row for row in proof_pack.carrier_decisions}
    assert set(carrier_roles) == {
        'carrier.raw-memmap',
        'carrier.npy-open-memmap',
        'carrier.rust-mmap-shared-memory',
        'carrier.safetensors',
        'carrier.arrow-ipc-mmap',
        'carrier.zarr-v3',
        'carrier.icechunk',
        'carrier.parquet-iceberg',
    }
    assert carrier_roles['carrier.zarr-v3'].strict_memmap_replacement is False
    assert carrier_roles['carrier.zarr-v3'].same_host_memory_mapping is False
    assert carrier_roles['carrier.raw-memmap'].same_host_memory_mapping is True
    assert carrier_roles['carrier.safetensors'].mutable is False
    assert carrier_roles['carrier.arrow-ipc-mmap'].inline_metadata is True
    assert carrier_roles['carrier.rust-mmap-shared-memory'].mutable is True

    benchmark = {row.benchmark_id: row for row in proof_pack.benchmark_observations}
    large_zarr = benchmark['bench.large.zarr-v3.row-uncompressed-copy']
    assert (
        benchmark['bench.large.npy-open-memmap.row-copy'].logical_read_mb_per_wall_s
        > large_zarr.logical_read_mb_per_wall_s
    )
    assert (
        benchmark['bench.large.raw-memmap.row-copy'].logical_read_mb_per_wall_s
        > large_zarr.logical_read_mb_per_wall_s
    )
    publication_contract = proof_pack.publication_contract
    observation_ids = {row.observation_id for row in publication_contract.consumer_observations}
    assert 'consumer.alphasim-dmgr.intraday-direct-memmap' in observation_ids
    assert 'consumer.alphasim-dmgr.utility-derived-shape' in observation_ids
    assert 'consumer.micro-poc.atomic-manifest' in observation_ids

    candidates = {
        row.evaluation_id: row for row in publication_contract.carrier_candidate_evaluations
    }
    assert candidates['candidate.raw-memmap.first-hot-carrier'].selected_first_hot_carrier is True
    assert (
        candidates['candidate.npy-open-memmap.first-hot-carrier'].selected_first_hot_carrier is True
    )
    assert candidates['candidate.zarr-v3.durable-array-store'].memory_sharing_fit.startswith('weak')
    assert all(not row.strict_memmap_upper_replacement for row in candidates.values())
    assert 'not-production-sla' in proof_pack.conclusions[-1]


def test_terminal_hot_path_proof_pack_validation_rejects_missing_pack() -> None:
    assert validate_terminal_hot_path_proof_packs(()) == (
        'missing terminal native hot-path proof packs: '
        'native-hot-path.alpha-publication-role-split',
    )


def test_terminal_subject_card_validation_rejects_missing_kind() -> None:
    card = terminal_subject_cards()[0]
    missing_ids = sorted(set(REQUIRED_TERMINAL_SUBJECT_CARDS) - {card.subject_id})

    assert _validate_terminal_subject_cards((card,)) == (
        f'missing terminal subject cards: {",".join(missing_ids)}',
        'terminal subject cards must include the docs kind',
        'terminal subject cards must include the dataset kind',
        'terminal subject cards must include the feature kind',
        'terminal subject cards must include the model kind',
        'terminal subject cards must include the backtest kind',
        'terminal subject cards must include the service kind',
        'terminal subject cards must include the hot_projection kind',
    )


def test_terminal_style_audit_validation_rejects_missing_surface() -> None:
    audit = terminal_style_audits()[0]
    missing_ids = sorted(set(REQUIRED_TERMINAL_STYLE_AUDITS) - {audit.audit_id})

    assert validate_terminal_style_audits((audit,)) == (
        f'missing terminal implementation style audits: {",".join(missing_ids)}',
        'terminal implementation style audits must include the runner surface',
        'terminal implementation style audits must include the service surface',
        'terminal implementation style audits must include the policy surface',
        'terminal implementation style audits must include the adapter surface',
        'terminal implementation style audits must include the data_pipeline surface',
    )


def test_terminal_style_example_validation_rejects_missing_surface_and_rail() -> None:
    example = terminal_style_examples()[0]
    missing_ids = sorted(set(REQUIRED_TERMINAL_STYLE_EXAMPLES) - {example.example_id})

    assert _validate_terminal_style_examples((example,)) == (
        f'missing terminal implementation style examples: {",".join(missing_ids)}',
        'terminal implementation style examples must include the shared rail',
        'terminal implementation style examples must include the capability rail',
        'terminal implementation style examples must include the adapter surface',
        'terminal implementation style examples must include the data_pipeline surface',
    )


def test_terminal_style_gate_validation_rejects_missing_surface() -> None:
    gate = terminal_style_gates()[0]
    missing_ids = sorted(set(REQUIRED_TERMINAL_STYLE_GATES) - {gate.gate_id})

    assert _validate_terminal_style_gates((gate,)) == (
        f'missing terminal implementation style gates: {",".join(missing_ids)}',
        'terminal implementation style gates must include the adapter surface',
        'terminal implementation style gates must include the data_pipeline surface',
    )


def test_collect_terminal_framework_overclaim_issues_flags_current_support_claim(
    tmp_path: Path,
) -> None:
    doc = tmp_path / 'docs' / 'guide.md'
    doc.parent.mkdir()
    doc.write_text(
        'Pants is current-active production support for proof graph selection.\n',
        encoding='utf-8',
    )

    assert collect_terminal_framework_overclaim_issues(tmp_path, paths=(doc,)) == (
        'docs/guide.md:1: target framework `pants` is described with current-support language '
        'without a target-design qualifier',
    )


def test_collect_terminal_framework_overclaim_issues_allows_target_design_qualifier(
    tmp_path: Path,
) -> None:
    doc = tmp_path / 'docs' / 'guide.md'
    doc.parent.mkdir()
    doc.write_text(
        'Pants is target-design, not current-active support for proof graph selection.\n',
        encoding='utf-8',
    )

    assert collect_terminal_framework_overclaim_issues(tmp_path, paths=(doc,)) == ()
