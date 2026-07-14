"""Terminal architecture subject-card rows.

Responsibility: expose BP-034 subject-card records for bounded agent and proof navigation.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no repository scanning, proof execution, provider IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_BACKTEST
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_DATASET
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_DOCS
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_FEATURE
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_HOT_PROJECTION
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_MODEL
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_PACKAGE
from di_effect_contracts.repo.subjects.cards import SUBJECT_CARD_KIND_SERVICE
from di_effect_contracts.repo.subjects.cards import SubjectCard
from di_effect_contracts.repo.subjects.cards import build_subject_card

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_SUBJECT_CARDS = (
    'subject.package.contract-records',
    'subject.docs.terminal-architecture-blueprint',
    'subject.dataset.quant-market-data',
    'subject.feature.pit-alpha-feature-set',
    'subject.model.promotion-contract',
    'subject.backtest.strategy-contract',
    'subject.service.signal-boundary',
    'subject.hot-projection.alpha-matrix-publication',
)
REQUIRED_TERMINAL_SUBJECT_CARD_KINDS = (
    SUBJECT_CARD_KIND_PACKAGE,
    SUBJECT_CARD_KIND_DOCS,
    SUBJECT_CARD_KIND_DATASET,
    SUBJECT_CARD_KIND_FEATURE,
    SUBJECT_CARD_KIND_MODEL,
    SUBJECT_CARD_KIND_BACKTEST,
    SUBJECT_CARD_KIND_SERVICE,
    SUBJECT_CARD_KIND_HOT_PROJECTION,
)

# ============================================================================
# Public API
# ============================================================================


def terminal_subject_cards() -> tuple[SubjectCard, ...]:
    """Return terminal subject cards for BP-034 package, docs, and capability subjects."""
    return (
        build_subject_card(
            subject_id='subject.package.contract-records',
            subject_kind=SUBJECT_CARD_KIND_PACKAGE,
            rail='shared',
            owner_package='di-effect-contracts',
            owner_surface='packages/di-effect-contracts/src/di_effect_contracts/repo',
            contract_refs=(
                'openspec/specs/package-isolation/spec.md',
                'openspec/specs/repo-ontology-governance/spec.md',
            ),
            allowed_root_refs=(
                'packages/di-effect-contracts',
                'tests/unit/di_effect_contracts',
            ),
            ir_family_refs=('subject-graph-ir', 'proof-graph-ir'),
            artifact_refs=('SubjectCard', 'ArtifactEnvelope', 'FrameworkRoleMembrane'),
            proof_closure_refs=('module-layout', 'contract-record-unit-tests'),
            proof_command_refs=(
                'di-effect repo check layout module-layout',
                'python -m pytest --no-cov tests/unit/di_effect_contracts',
            ),
            evidence_refs=('pytest-contract-record-output', 'module-layout-output'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=('package-tree-dump', 'hidden-import-scan-state'),
            token_budget_note=_note(
                'Use owner root, contract refs, and focused contract tests only.'
            ),
        ),
        build_subject_card(
            subject_id='subject.docs.terminal-architecture-blueprint',
            subject_kind=SUBJECT_CARD_KIND_DOCS,
            rail='system',
            owner_package='docs',
            owner_surface='docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md',
            contract_refs=(
                'openspec/specs/document-lifecycle/spec.md',
                'openspec/specs/ir-governance/spec.md',
            ),
            allowed_root_refs=(
                'docs/operations/blueprint',
                'docs/operations/closeout',
                'openspec/specs',
            ),
            ir_family_refs=('openspec-change-ir', 'subject-graph-ir', 'handoff-ir'),
            artifact_refs=('terminal-blueprint', 'target-architecture-rationale'),
            proof_closure_refs=('docs-registry-check', 'openspec-validation'),
            proof_command_refs=(
                'di-effect docs check fast',
                'di-effect repo openspec official validate --all',
            ),
            evidence_refs=('docs-check-output', 'openspec-validate-output'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=('bulk-extraction-copy', 'prose-only-current-support-claim'),
            token_budget_note=_note(
                'Use blueprint sections and absorption refs, not the archived extraction.'
            ),
        ),
        build_subject_card(
            subject_id='subject.dataset.quant-market-data',
            subject_kind=SUBJECT_CARD_KIND_DATASET,
            rail='capability',
            owner_package='di-effect-data',
            owner_surface='packages/di-effect-data/src/di_effect_data/pipeline/spec/dataset.py',
            contract_refs=(
                'openspec/specs/data-platform/spec.md',
                'docs/guides/data-platform/data-platform-overview.md',
            ),
            allowed_root_refs=(
                'packages/di-effect-data/src/di_effect_data/pipeline',
                'packages/di-effect-data/src/di_effect_data/io',
                'tests/unit/di_effect_data/pipeline',
            ),
            ir_family_refs=('data-source-ir', 'dataset-ir', 'evidence-ir'),
            artifact_refs=('DatasetContract', 'PipelineSpec', 'EvidenceBundle'),
            proof_closure_refs=('pipeline-spec-validation', 'data-platform-contract-tests'),
            proof_command_refs=(
                'python -m pytest --no-cov tests/unit/di_effect_data/pipeline',
                'di-effect repo openspec official validate --all',
            ),
            evidence_refs=('pipeline-spec-test-output', 'data-platform-spec-validation'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=(
                'warehouse-table-as-only-truth',
                'connector-config-as-authority',
            ),
            token_budget_note=_note(
                'Use dataset contract refs and PIT proof seeds instead of table samples.'
            ),
        ),
        build_subject_card(
            subject_id='subject.feature.pit-alpha-feature-set',
            subject_kind=SUBJECT_CARD_KIND_FEATURE,
            rail='capability',
            owner_package='di-effect-data',
            owner_surface='docs/guides/data-platform/feature-store-ml.md',
            contract_refs=(
                'openspec/specs/data-platform/spec.md',
                'docs/guides/data-platform/domain-modeling.md',
            ),
            allowed_root_refs=(
                'examples/data_platform/feature_store',
                'packages/di-effect-data/src/di_effect_data/quality',
                'tests/integration/data_platform/test_data_platform_examples.py',
            ),
            ir_family_refs=('feature-ir', 'label-ir', 'evidence-ir'),
            artifact_refs=('FeatureContract', 'LabelContract', 'QualityEvidence'),
            proof_closure_refs=('feature-pit-example-proof', 'quality-definition-tests'),
            proof_command_refs=(
                'python -m pytest --no-cov tests/unit/di_effect_data/quality',
                'python -m pytest --no-cov tests/integration/data_platform/test_data_platform_examples.py',
            ),
            evidence_refs=('feature-store-example-output', 'quality-proof-output'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=('feature-store-as-authority', 'notebook-output-as-authority'),
            token_budget_note=_note(
                'Use feature and label refs, not notebook state or store UI state.'
            ),
        ),
        build_subject_card(
            subject_id='subject.model.promotion-contract',
            subject_kind=SUBJECT_CARD_KIND_MODEL,
            rail='capability',
            owner_package='di-effect-data',
            owner_surface='docs/guides/data-platform/feature-store-ml.md',
            contract_refs=(
                'openspec/specs/data-platform/spec.md',
                'docs/guides/data-platform/data-platform-overview.md',
            ),
            allowed_root_refs=(
                'docs/guides/data-platform',
                'examples/data_platform/feature_store',
                'tests/integration/data_platform',
            ),
            ir_family_refs=('training-ir', 'model-ir', 'evidence-ir'),
            artifact_refs=('TrainingContract', 'ModelContract', 'ModelArtifact'),
            proof_closure_refs=('reproducible-training-proof', 'promotion-evidence-proof'),
            proof_command_refs=(
                'di-effect repo openspec official validate --all',
                'python -m pytest --no-cov tests/integration/data_platform/test_data_platform_examples.py',
            ),
            evidence_refs=('model-card-evidence', 'promotion-transition-evidence'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=('model-registry-lifecycle-truth', 'experiment-ui-as-authority'),
            token_budget_note=_note(
                'Use model contract and evidence refs; registries remain projections.'
            ),
        ),
        build_subject_card(
            subject_id='subject.backtest.strategy-contract',
            subject_kind=SUBJECT_CARD_KIND_BACKTEST,
            rail='capability',
            owner_package='di-effect-data',
            owner_surface='docs/guides/data-platform/data-platform-overview.md',
            contract_refs=(
                'openspec/specs/data-platform/spec.md',
                'docs/guides/data-platform/quant-platform-blueprint.md',
            ),
            allowed_root_refs=(
                'docs/guides/data-platform',
                'examples/data_platform',
                'tests/e2e/data_platform',
            ),
            ir_family_refs=('backtest-ir', 'portfolio-risk-ir', 'evidence-ir'),
            artifact_refs=('BacktestContract', 'MarketDataSnapshot', 'PerformanceEvidence'),
            proof_closure_refs=('backtest-replay-proof', 'risk-constraint-proof'),
            proof_command_refs=(
                'python -m pytest --no-cov tests/e2e/data_platform/test_quant_daily_e2e.py',
                'di-effect repo openspec official validate --all',
            ),
            evidence_refs=('backtest-replay-output', 'risk-proof-output'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=(
                'engine-specific-backtest-semantics',
                'broker-state-as-authority',
            ),
            token_budget_note=_note(
                'Use strategy, data snapshot, and risk refs instead of engine payloads.'
            ),
        ),
        build_subject_card(
            subject_id='subject.service.signal-boundary',
            subject_kind=SUBJECT_CARD_KIND_SERVICE,
            rail='capability',
            owner_package='di-effect-data',
            owner_surface='docs/guides/data-platform/data-apis-sharing.md',
            contract_refs=(
                'openspec/specs/data-platform/spec.md',
                'docs/guides/data-platform/reference-services.md',
            ),
            allowed_root_refs=(
                'docs/guides/data-platform',
                'packages/di-effect-data/src/di_effect_data/artifacts',
                'tests/unit/di_effect_data/artifacts',
            ),
            ir_family_refs=('signal-ir', 'service-boundary-ir', 'evidence-ir'),
            artifact_refs=('SignalContract', 'ServiceBoundaryIR', 'DataApiContract'),
            proof_closure_refs=('service-contract-tests', 'data-api-contract-tests'),
            proof_command_refs=(
                'python -m pytest --no-cov tests/unit/di_effect_data/artifacts',
                'di-effect repo openspec official validate --all',
            ),
            evidence_refs=('data-api-contract-output', 'service-boundary-validation'),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=(
                'transport-schema-as-authority',
                'service-payload-as-authority',
            ),
            token_budget_note=_note('Use service boundary refs, not generated transport payloads.'),
        ),
        build_subject_card(
            subject_id='subject.hot-projection.alpha-matrix-publication',
            subject_kind=SUBJECT_CARD_KIND_HOT_PROJECTION,
            rail='capability',
            owner_package='di-effect-data',
            owner_surface='packages/di-effect-data/src/di_effect_data/memmap/spec',
            contract_refs=(
                'openspec/specs/data-platform/spec.md',
                'docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md',
            ),
            allowed_root_refs=(
                'packages/di-effect-data/src/di_effect_data/memmap',
                'tests/unit/di_effect_data/memmap',
                'packages/di-effect-contracts/src/di_effect_contracts/repo/proofs/hot_path',
            ),
            ir_family_refs=('native-hot-path-ir', 'carrier-publication-ir', 'evidence-ir'),
            artifact_refs=('NativeHotPathIR', 'HotMatrixPublication', 'NativeHotPathProofPack'),
            proof_closure_refs=('hot-path-carrier-role-split', 'memmap-contract-tests'),
            proof_command_refs=(
                'python -m pytest --no-cov tests/unit/di_effect_data/memmap',
                'python -m pytest --no-cov tests/unit/di_effect_contracts/test_hot_path_proof_pack.py',
            ),
            evidence_refs=(
                'poc.native-hot-path-carrier-results',
                'native-hot-path-proof-pack-test-output',
            ),
            chronicle_refs=('ChronicleFactIR',),
            forbidden_context_refs=('raw-file-convention', 'unfenced-shared-mutation'),
            token_budget_note=_note(
                'Use publication manifest and proof-pack refs, not array chunks.'
            ),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _note(value: str) -> str:
    return value
