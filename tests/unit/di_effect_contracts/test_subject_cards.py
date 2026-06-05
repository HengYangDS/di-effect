"""Tests for agent-facing subject-card contract records."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_SCHEMA_VERSION
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_SUPPORT_CLAIM
from di_effect_contracts.repo.subjects.cards import build_subject_card
from di_effect_contracts.repo.subjects.cards import validate_subject_card
from di_effect_contracts.repo.subjects.cards import validate_subject_cards

# ============================================================================
# Tests
# ============================================================================


def test_subject_card_projects_schema_and_normalized_fields() -> None:
    card = build_subject_card(
        subject_id=' subject.dataset.quant-market-data ',
        subject_kind=' Dataset ',
        rail=' Capability ',
        owner_package='di-effect-data',
        owner_surface=' packages/di-effect-data/src/di_effect_data/pipeline/spec/dataset.py ',
        contract_refs=[' openspec/specs/data-platform/spec.md '],
        allowed_root_refs=[' packages/di-effect-data/src/di_effect_data/pipeline '],
        ir_family_refs=[' dataset-ir ', 'evidence-ir'],
        artifact_refs=[' DatasetContract '],
        proof_closure_refs=[' pipeline-spec-validation '],
        proof_command_refs=[' python -m pytest --no-cov tests/unit/di_effect_data/pipeline '],
        evidence_refs=[' pipeline-spec-test-output '],
        chronicle_refs=[' ChronicleFactIR '],
        forbidden_context_refs=[' warehouse-table-as-only-truth '],
        token_budget_note=' Bounded refs only. ',
        support_claim=' Target-Subject-Card-Only ',
    )

    assert validate_subject_card(card) == ()
    assert card.to_dict() == {
        'schema_version': SUBJECT_CARD_SCHEMA_VERSION,
        'subject_id': 'subject.dataset.quant-market-data',
        'subject_kind': 'dataset',
        'rail': 'capability',
        'owner_package': 'di-effect-data',
        'owner_surface': 'packages/di-effect-data/src/di_effect_data/pipeline/spec/dataset.py',
        'contract_refs': ['openspec/specs/data-platform/spec.md'],
        'allowed_root_refs': ['packages/di-effect-data/src/di_effect_data/pipeline'],
        'ir_family_refs': ['dataset-ir', 'evidence-ir'],
        'artifact_refs': ['DatasetContract'],
        'proof_closure_refs': ['pipeline-spec-validation'],
        'proof_command_refs': ['python -m pytest --no-cov tests/unit/di_effect_data/pipeline'],
        'evidence_refs': ['pipeline-spec-test-output'],
        'chronicle_refs': ['ChronicleFactIR'],
        'forbidden_context_refs': ['warehouse-table-as-only-truth'],
        'token_budget_note': 'Bounded refs only.',
        'support_claim': SUBJECT_CARD_SUPPORT_CLAIM,
    }


def test_subject_card_validation_rejects_empty_and_unsupported_fields() -> None:
    card = build_subject_card(
        subject_id='subject.bad',
        subject_kind='notebook',
        rail='vendor',
        owner_package='',
        owner_surface='',
        token_budget_note='',
        support_claim='current-support',
    )

    assert validate_subject_card(card) == (
        'subject.bad missing owner_package',
        'subject.bad missing owner_surface',
        'subject.bad missing token_budget_note',
        'subject.bad missing contract_refs',
        'subject.bad missing allowed_root_refs',
        'subject.bad missing ir_family_refs',
        'subject.bad missing artifact_refs',
        'subject.bad missing proof_closure_refs',
        'subject.bad missing proof_command_refs',
        'subject.bad missing evidence_refs',
        'subject.bad missing chronicle_refs',
        'subject.bad missing forbidden_context_refs',
        'subject.bad uses unsupported rail: vendor',
        'subject.bad uses unsupported subject kind: notebook',
        'subject.bad support claim must be target-subject-card-only',
    )


def test_subject_cards_validation_reports_missing_kinds_and_ids() -> None:
    card = build_subject_card(
        subject_id='subject.package.contract-records',
        subject_kind='package',
        rail='shared',
        owner_package='di-effect-contracts',
        owner_surface='packages/di-effect-contracts/src/di_effect_contracts/repo',
        contract_refs=('openspec/specs/package-isolation/spec.md',),
        allowed_root_refs=('packages/di-effect-contracts',),
        ir_family_refs=('subject-graph-ir',),
        artifact_refs=('SubjectCard',),
        proof_closure_refs=('module-layout',),
        proof_command_refs=('di-effect repo check layout module-layout',),
        evidence_refs=('module-layout-output',),
        chronicle_refs=('ChronicleFactIR',),
        forbidden_context_refs=('package-tree-dump',),
        token_budget_note='bounded refs',
    )

    assert validate_subject_cards(
        (card,),
        required_subject_ids=(
            'subject.package.contract-records',
            'subject.dataset.quant-market-data',
        ),
        required_subject_kinds=('package', 'dataset'),
        missing_label='terminal subject cards',
    ) == (
        'missing terminal subject cards: subject.dataset.quant-market-data',
        'terminal subject cards must include the dataset kind',
    )


def test_subject_cards_validation_reports_duplicate_ids() -> None:
    card = build_subject_card(
        subject_id='subject.service.signal-boundary',
        subject_kind='service',
        rail='capability',
        owner_package='di-effect-data',
        owner_surface='docs/guides/data-platform/data-apis-sharing.md',
        contract_refs=('openspec/specs/data-platform/spec.md',),
        allowed_root_refs=('docs/guides/data-platform',),
        ir_family_refs=('service-boundary-ir',),
        artifact_refs=('ServiceBoundaryIR',),
        proof_closure_refs=('service-contract-tests',),
        proof_command_refs=('di-effect repo openspec official validate --all',),
        evidence_refs=('service-boundary-validation',),
        chronicle_refs=('ChronicleFactIR',),
        forbidden_context_refs=('transport-schema-as-authority',),
        token_budget_note='bounded refs',
    )

    assert validate_subject_cards((card, card)) == (
        'duplicate subject card: subject.service.signal-boundary',
    )
