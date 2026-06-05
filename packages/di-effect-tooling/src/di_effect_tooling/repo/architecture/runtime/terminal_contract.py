"""Terminal architecture contract helpers.

Responsibility: expose terminal IR families and selected framework role membranes as structured
target evidence.
Usage: import from architecture proof tests, planning projections, and future policy checks.
Boundary: read-only contract validation only; no provider execution, backend execution, network IO,
or native runtime invocation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence
from pathlib import Path

from attrs import field
from attrs import frozen

from di_effect_stdlib.io.text import read_lines
from di_effect_tooling.repo.architecture.runtime.terminal_records import SUPPORT_STATUS_CURRENT_LTS
from di_effect_tooling.repo.architecture.runtime.terminal_records import (
    SUPPORT_STATUS_DEFERRED_POST_LTS,
)
from di_effect_tooling.repo.architecture.runtime.terminal_records import (
    SUPPORT_STATUS_TARGET_DESIGN,
)
from di_effect_tooling.repo.architecture.runtime.terminal_records import TerminalIRFamily
from di_effect_tooling.repo.architecture.runtime.terminal_records import TerminalRoleMembrane

# ============================================================================
# Types and Constants
# ============================================================================

TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION = 'di-effect.terminal-architecture-contract.v1'
TERMINAL_ARCHITECTURE_CONTRACT_ID = 'terminal-architecture.di-effect-kernel-compiler'
TERMINAL_SUPPORT_CLAIM = 'target-contract-only'
TERMINAL_PUBLIC_FLOW = ('Declare', 'Compile', 'Run', 'Prove', 'Evolve')
TERMINAL_IMPLEMENTATION_FLOW = (
    'Declaration',
    'ArtifactEnvelope',
    'TypedIR',
    'EffectProgram',
    'InjectedHandlerEnv',
    'Result',
    'EvidenceBundle',
    'ChronicleFact',
)
REQUIRED_TERMINAL_IR_FAMILIES = (
    'intent-ir',
    'subject-graph-ir',
    'transition-plan-ir',
    'execution-ir',
    'carrier-publication-ir',
    'native-hot-path-ir',
    'evidence-ir',
)
REQUIRED_TERMINAL_ROLE_MEMBRANES = (
    'membrane.proof.pants',
    'membrane.delivery.dagger',
    'membrane.hotpath.rust',
    'membrane.carrier.arrow',
    'membrane.carrier.parquet',
    'membrane.carrier.zarr',
    'membrane.data.ingest.seatunnel',
    'membrane.data.warehouse.dolphindb',
)
_ALLOWED_SUPPORT_STATUSES = frozenset(
    {
        SUPPORT_STATUS_CURRENT_LTS,
        SUPPORT_STATUS_TARGET_DESIGN,
        SUPPORT_STATUS_DEFERRED_POST_LTS,
    }
)
_ACTIVE_DOC_SKIP_PARTS = frozenset({'archive', '_generated'})
_CURRENT_SUPPORT_MARKERS = (
    'current-active',
    'current active',
    'current support',
    'implemented support',
    'production support',
)
_TARGET_QUALIFIERS = (
    'target-design',
    'target design',
    'target-contract',
    'target contract',
    'not current',
    'unsupported',
    'deferred',
    'optional probe',
    'compatibility lane',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class TerminalArchitectureContract:
    """Read-only terminal architecture contract."""

    contract_id: str = TERMINAL_ARCHITECTURE_CONTRACT_ID
    public_flow: tuple[str, ...] = TERMINAL_PUBLIC_FLOW
    implementation_flow: tuple[str, ...] = TERMINAL_IMPLEMENTATION_FLOW
    support_claim: str = TERMINAL_SUPPORT_CLAIM
    ir_families: tuple[TerminalIRFamily, ...] = field(factory=tuple, converter=tuple)
    role_membranes: tuple[TerminalRoleMembrane, ...] = field(factory=tuple, converter=tuple)

    def __attrs_post_init__(self) -> None:
        """Install default terminal families and membranes when omitted."""
        if not self.ir_families:
            object.__setattr__(self, 'ir_families', terminal_ir_families())
        if not self.role_membranes:
            object.__setattr__(self, 'role_membranes', terminal_role_membranes())

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly terminal contract projection."""
        return {
            'schema_version': TERMINAL_ARCHITECTURE_CONTRACT_SCHEMA_VERSION,
            'contract_id': self.contract_id,
            'public_flow': list(self.public_flow),
            'implementation_flow': list(self.implementation_flow),
            'support_claim': self.support_claim,
            'ir_families': [row.to_dict() for row in self.ir_families],
            'role_membranes': [row.to_dict() for row in self.role_membranes],
        }


def terminal_ir_families() -> tuple[TerminalIRFamily, ...]:
    """Return the first terminal IR-family contract set."""
    return (
        TerminalIRFamily(
            family_id='intent-ir',
            rail='system',
            owns='clarified intent, assumptions, ambiguity, and subject hints',
            allowed_backends=('chat-importer', 'issue-adapter', 'mcp-trigger', 'schedule-trigger'),
            forbidden_ownership=('hidden-agent-memory', 'provider-session-state'),
        ),
        TerminalIRFamily(
            family_id='subject-graph-ir',
            rail='system',
            owns='subject owners, proof closures, and dependency edges',
            allowed_backends=('repo-scanner', 'pants-target-graph', 'semantic-graph-projection'),
            forbidden_ownership=('filesystem-search-as-truth', 'provider-native-project-graph'),
        ),
        TerminalIRFamily(
            family_id='transition-plan-ir',
            rail='system',
            owns='ordered governed transitions with proof and rollback policy',
            allowed_backends=('di-effect', 'temporal', 'dagger'),
            forbidden_ownership=('workflow-engine-state', 'ci-yaml-as-semantic-truth'),
        ),
        TerminalIRFamily(
            family_id='execution-ir',
            rail='shared',
            owns='binding of one artifact to one runtime profile',
            allowed_backends=(
                'temporal',
                'dagger',
                'seatunnel',
                'dolphindb',
                'rust',
                'local-python',
            ),
            forbidden_ownership=('vendor-payload-as-authoring-source',),
        ),
        TerminalIRFamily(
            family_id='carrier-publication-ir',
            rail='capability',
            owns='file and protocol publication contract for portable carriers',
            allowed_backends=('arrow-ipc', 'parquet', 'zarr-v3', 'icechunk', 'safetensors'),
            forbidden_ownership=('carrier-format-as-semantic-owner',),
        ),
        TerminalIRFamily(
            family_id='native-hot-path-ir',
            rail='capability',
            owns='layout, dtype, update epoch, memory sharing, and publication fences',
            allowed_backends=('rust-mmap', 'numpy-memmap', 'arrow-ipc-mmap', 'shared-memory'),
            forbidden_ownership=('raw-file-convention', 'unfenced-shared-mutation'),
        ),
        TerminalIRFamily(
            family_id='evidence-ir',
            rail='shared',
            owns='lineage, telemetry, quality, provenance, and replay refs',
            allowed_backends=(
                'openlineage',
                'opentelemetry',
                'openmetadata',
                'repo-evidence-store',
            ),
            forbidden_ownership=('dashboard-state-as-fact', 'provider-log-as-chronicle'),
        ),
    )


def terminal_role_membranes() -> tuple[TerminalRoleMembrane, ...]:
    """Return first terminal role membranes for selected framework anchors."""
    return (
        TerminalRoleMembrane(
            membrane_id='membrane.proof.pants',
            domain='system.proof',
            owner_package='di-effect-tooling',
            owner_ref='di_effect_tooling.repo.architecture.runtime.terminal_contract',
            framework='pants',
            role='proof-graph-and-changed-scope-target-selection',
            role_kind='proof_tool',
            canonical_inputs=('SubjectGraphIR', 'ProofGraphIR', 'changed file set'),
            runtime_outputs=('pants target selection', 'proof selection evidence'),
            proof_obligations=('changed-scope-parity', 'no-false-negative-selection'),
            fallback_path='existing repo proof commands remain callable',
            warm_alternate='current changed-scope and policy-step catalog',
            cold_exit_substrate='pytest, ruff, type-check, docs, and OpenSpec commands',
            forbidden_ownership=('semantic-subject-truth', 'chronicle-fact-truth'),
            deletion_test='Pants can be disabled while repo-owned proof commands still prove subjects.',
            agent_budget_note='Use generated target/proof packets instead of repo-wide search.',
            performance_note='Measure changed-proof latency and false-negative parity before promotion.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.delivery.dagger',
            domain='system.delivery',
            owner_package='di-effect-tooling',
            owner_ref='di_effect_tooling.repo.architecture.runtime.terminal_contract',
            framework='dagger',
            role='local-hosted-cloud-delivery-program',
            role_kind='effect_handler',
            canonical_inputs=('TransitionPlanIR', 'ProofGraphIR', 'container profile'),
            runtime_outputs=('dagger pipeline run', 'delivery evidence refs'),
            proof_obligations=('local-hosted-parity', 'evidence-output-parity'),
            fallback_path='hosted CI YAML remains a thin launcher',
            warm_alternate='current local command-plane proof flow',
            cold_exit_substrate='repo command invocations and Docker Compose profiles',
            forbidden_ownership=('transition-semantics', 'proof-selection-truth'),
            deletion_test='Dagger pipeline removal leaves equivalent repo commands and evidence refs.',
            agent_budget_note='Agents reference one delivery packet instead of CI YAML and shell logs.',
            performance_note='Compare local and hosted wall time plus cache hit behavior before promotion.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.hotpath.rust',
            domain='capability.hot-path',
            owner_package='di-effect-data',
            owner_ref='NativeHotPathIR target contract',
            framework='rust',
            role='native-hot-path-provider-rail',
            role_kind='effect_handler',
            canonical_inputs=('NativeHotPathIR', 'HotMatrixPublication', 'ArtifactEnvelope'),
            runtime_outputs=('native kernel artifact', 'fence evidence', 'benchmark evidence'),
            proof_obligations=(
                'python-rust-parity',
                'ffi-boundary-proof',
                'benchmark-regression-proof',
            ),
            fallback_path='Python/NumPy/Arrow handler remains available behind the same IR',
            warm_alternate='numpy.memmap or Arrow IPC mmap projection',
            cold_exit_substrate='carrier manifest plus Python handler',
            forbidden_ownership=('semantic-core', 'dataset-contract', 'feature-contract'),
            deletion_test='Rust handler can be removed while HotMatrixPublication semantics remain.',
            agent_budget_note='Expose benchmark/evidence refs, not large native logs.',
            performance_note='Promote only after representative alpha-reader latency and consistency proof.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.carrier.arrow',
            domain='capability.carrier',
            owner_package='di-effect-data',
            owner_ref='CarrierPublicationIR target contract',
            framework='arrow',
            role='columnar-interchange-abi-and-mmap-handoff',
            role_kind='compiler_target',
            canonical_inputs=('CarrierPublicationIR', 'SchemaContract', 'ArtifactEnvelope'),
            runtime_outputs=('arrow-ipc artifact', 'schema evidence'),
            proof_obligations=('schema-roundtrip', 'mmap-read-smoke'),
            fallback_path='Parquet or in-memory table projection',
            warm_alternate='parquet',
            cold_exit_substrate='schema contract plus tabular archive',
            forbidden_ownership=('dataset-identity', 'quality-truth', 'chronicle-fact'),
            deletion_test='Arrow artifact can be regenerated from repo-owned publication contract.',
            agent_budget_note='Agents consume schema and artifact refs instead of table previews.',
            performance_note='Track zero-copy or mmap read value separately from semantic correctness.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.carrier.parquet',
            domain='capability.carrier',
            owner_package='di-effect-data',
            owner_ref='CarrierPublicationIR target contract',
            framework='parquet',
            role='durable-tabular-archive-and-cold-exit',
            role_kind='compiler_target',
            canonical_inputs=('CarrierPublicationIR', 'DatasetContract', 'SchemaContract'),
            runtime_outputs=('parquet artifact', 'archive evidence'),
            proof_obligations=('schema-roundtrip', 'cold-replay-smoke'),
            fallback_path='Arrow IPC for local interchange',
            warm_alternate='arrow-ipc',
            cold_exit_substrate='object-store file set plus manifest',
            forbidden_ownership=('warehouse-state-truth', 'dataset-contract-truth'),
            deletion_test='Parquet files can be rebuilt from warehouse/export artifacts and manifest.',
            agent_budget_note='Use manifest refs instead of embedding row samples in agent packets.',
            performance_note='Optimize for durable replay and cross-engine reads, not hot mutable arrays.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.carrier.zarr',
            domain='capability.carrier',
            owner_package='di-effect-data',
            owner_ref='CarrierPublicationIR target contract',
            framework='zarr',
            role='durable-governed-n-dimensional-array-publication',
            role_kind='compiler_target',
            canonical_inputs=('CarrierPublicationIR', 'ArrayContract', 'ArtifactEnvelope'),
            runtime_outputs=('zarr-v3 store', 'array metadata evidence'),
            proof_obligations=('metadata-roundtrip', 'chunk-consistency-proof'),
            fallback_path='same-host hot arrays use mmap or Arrow where latency dominates',
            warm_alternate='icechunk',
            cold_exit_substrate='array contract plus object-store chunks',
            forbidden_ownership=('feature-meaning', 'hot-refresh-protocol', 'chronicle-fact'),
            deletion_test='Zarr store can be replaced by another carrier without changing ArrayContract.',
            agent_budget_note='Agents inspect array metadata refs, not chunk payloads.',
            performance_note='Use for durable array publication; do not promote as universal memmap replacement.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.data.ingest.seatunnel',
            domain='capability.ingest',
            owner_package='di-effect-data',
            owner_ref='di_effect_data.platform.target_architecture',
            framework='seatunnel',
            role='primary-ingest-and-cdc-target',
            role_kind='effect_handler',
            canonical_inputs=('DataSourceContract', 'DatasetContract', 'PipelineGraphIR'),
            runtime_outputs=('seatunnel plan', 'ingest evidence'),
            proof_obligations=('connector-profile-proof', 'replay-or-parity-evidence'),
            fallback_path='repo-owned ingest plan remains serializable',
            warm_alternate='flink',
            cold_exit_substrate='connector manifest plus transition plan artifacts',
            forbidden_ownership=(
                'dataset-semantics',
                'pipeline-semantics',
                'source-contract-truth',
            ),
            deletion_test='SeaTunnel plans can be regenerated from repo-owned artifacts.',
            agent_budget_note='Agent packets reference source and ingest-plan ids only.',
            performance_note='Measure connector coverage, replay latency, and failure recovery.',
        ),
        TerminalRoleMembrane(
            membrane_id='membrane.data.warehouse.dolphindb',
            domain='capability.warehouse',
            owner_package='di-effect-data',
            owner_ref='di_effect_data.platform.target_architecture',
            framework='dolphindb',
            role='quant-warehouse-and-pit-system-of-record-target',
            role_kind='effect_handler',
            canonical_inputs=('DatasetContract', 'ExecutionIR', 'WarehouseExecutionArtifact'),
            runtime_outputs=('dolphindb script', 'warehouse evidence'),
            proof_obligations=('pit-correctness-proof', 'native-script-render-proof'),
            fallback_path='portable archive and replay surfaces remain available',
            warm_alternate='file-archive-replay',
            cold_exit_substrate='Parquet archive plus dataset contracts',
            forbidden_ownership=('semantic-ir', 'query-logical-artifact', 'lineage-truth'),
            deletion_test='DolphinDB scripts are replaceable from execution artifacts.',
            agent_budget_note='Agents rely on contracts and evidence refs rather than warehouse UI state.',
            performance_note='Promote only after representative PIT/query/backtest-serving benchmarks.',
        ),
    )


def terminal_architecture_contract() -> TerminalArchitectureContract:
    """Return the terminal architecture target contract."""
    return TerminalArchitectureContract()


def validate_terminal_architecture_contract(
    contract: TerminalArchitectureContract,
) -> tuple[str, ...]:
    """Return validation issues for one terminal architecture contract."""
    issues = []
    if contract.support_claim != TERMINAL_SUPPORT_CLAIM:
        issues.append(f'support claim must be {TERMINAL_SUPPORT_CLAIM}')
    if contract.public_flow != TERMINAL_PUBLIC_FLOW:
        issues.append(
            'terminal public flow must remain Declare -> Compile -> Run -> Prove -> Evolve'
        )
    if contract.implementation_flow != TERMINAL_IMPLEMENTATION_FLOW:
        issues.append('terminal implementation flow must preserve DI-Effect lowering order')
    issues.extend(validate_terminal_ir_families(contract.ir_families))
    issues.extend(validate_terminal_role_membranes(contract.role_membranes))
    return tuple(issues)


def validate_terminal_ir_families(families: Sequence[TerminalIRFamily]) -> tuple[str, ...]:
    """Return validation issues for terminal IR-family records."""
    issues = []
    family_ids = [row.family_id for row in families]
    issues.extend(_duplicate_value_issues(family_ids, label='IR family'))
    missing = sorted(set(REQUIRED_TERMINAL_IR_FAMILIES) - set(family_ids))
    if missing:
        issues.append('missing terminal IR families: {}'.format(','.join(missing)))
    rails = {row.rail for row in families}
    if 'system' not in rails:
        issues.append('terminal IR families must include the system rail')
    if 'capability' not in rails:
        issues.append('terminal IR families must include the capability rail')
    for row in families:
        if not row.owns:
            issues.append(f'{row.family_id} missing owns description')
        if not row.allowed_backends:
            issues.append(f'{row.family_id} missing allowed backends')
        if not row.forbidden_ownership:
            issues.append(f'{row.family_id} missing forbidden ownership')
    return tuple(issues)


def validate_terminal_role_membranes(
    membranes: Sequence[TerminalRoleMembrane],
) -> tuple[str, ...]:
    """Return validation issues for terminal role membrane records."""
    issues = []
    membrane_ids = [row.membrane_id for row in membranes]
    issues.extend(_duplicate_value_issues(membrane_ids, label='role membrane'))
    missing = sorted(set(REQUIRED_TERMINAL_ROLE_MEMBRANES) - set(membrane_ids))
    if missing:
        issues.append('missing terminal role membranes: {}'.format(','.join(missing)))
    for row in membranes:
        issues.extend(_terminal_role_membrane_issues(row))
    return tuple(issues)


def collect_terminal_framework_overclaim_issues(
    root: Path,
    *,
    paths: Sequence[Path],
    membranes: Sequence[TerminalRoleMembrane] | None = None,
) -> tuple[str, ...]:
    """Return active-doc lines that overclaim target frameworks as current support."""
    effective_membranes = tuple(membranes or terminal_role_membranes())
    target_frameworks = sorted(
        {
            row.framework.lower()
            for row in effective_membranes
            if row.support_status != SUPPORT_STATUS_CURRENT_LTS
        }
    )
    issues = []
    for path in paths:
        rel_path = _relative_path(root, path)
        if _should_skip_active_doc_path(rel_path):
            continue
        for line_number, line in enumerate(read_lines(path, encoding='utf-8'), start=1):
            issues.extend(
                _line_overclaim_issues(
                    rel_path=rel_path,
                    line_number=line_number,
                    line=line,
                    target_frameworks=target_frameworks,
                )
            )
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _terminal_role_membrane_issues(row: TerminalRoleMembrane) -> list[str]:
    issues = []
    required_text = {
        'domain': row.domain,
        'owner_package': row.owner_package,
        'owner_ref': row.owner_ref,
        'framework': row.framework,
        'role': row.role,
        'role_kind': row.role_kind,
        'fallback_path': row.fallback_path,
        'warm_alternate': row.warm_alternate,
        'cold_exit_substrate': row.cold_exit_substrate,
        'deletion_test': row.deletion_test,
        'agent_budget_note': row.agent_budget_note,
        'performance_note': row.performance_note,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.membrane_id} missing {field_name}')
    required_sequences = {
        'canonical_inputs': row.canonical_inputs,
        'runtime_outputs': row.runtime_outputs,
        'proof_obligations': row.proof_obligations,
        'forbidden_ownership': row.forbidden_ownership,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.membrane_id} missing {field_name}')
    if row.support_status not in _ALLOWED_SUPPORT_STATUSES:
        issues.append(f'{row.membrane_id} uses unsupported support status: {row.support_status}')
    if row.support_status == SUPPORT_STATUS_CURRENT_LTS and not row.promotion_evidence_refs:
        issues.append(f'{row.membrane_id} current-lts support requires promotion evidence refs')
    if row.domain == 'global':
        issues.append(f'{row.membrane_id} must use a concrete owner domain rather than global')
    return issues


def _duplicate_value_issues(values: Iterable[str], *, label: str) -> list[str]:
    seen = set()
    duplicates = []
    for value in values:
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    return [f'duplicate {label}: {value}' for value in sorted(set(duplicates))]


def _relative_path(root: Path, path: Path) -> Path:
    try:
        return path.relative_to(root)
    except ValueError:
        return path


def _should_skip_active_doc_path(path: Path) -> bool:
    parts = set(path.parts)
    if parts & _ACTIVE_DOC_SKIP_PARTS:
        return True
    return path.suffix.lower() != '.md'


def _line_overclaim_issues(
    *,
    rel_path: Path,
    line_number: int,
    line: str,
    target_frameworks: Sequence[str],
) -> list[str]:
    normalized = line.lower()
    if not any(marker in normalized for marker in _CURRENT_SUPPORT_MARKERS):
        return []
    if any(qualifier in normalized for qualifier in _TARGET_QUALIFIERS):
        return []
    matched = [framework for framework in target_frameworks if framework in normalized]
    return [
        f'{rel_path.as_posix()}:{line_number}: target framework `{framework}` is described '
        'with current-support language without a target-design qualifier'
        for framework in matched
    ]
