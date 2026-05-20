"""Quant data-platform target architecture contract.

Responsibility: expose the selected Python 3.12+ quant platform target as structured data.
Usage: import from planning, proof, and capability-pack tests that need target-plane evidence.
Boundary: target contract only; no backend execution, network IO, or provider mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

QUANT_TARGET_ARCHITECTURE_SCHEMA_VERSION = 'di-effect.quant-target-architecture.v1'
PYTHON_TARGET_FLOOR = '>=3.12'
PRIMARY_WAREHOUSE = 'dolphindb'
PRIMARY_INGEST = 'seatunnel'
DEFAULT_INGEST_ENGINE = 'zeta'
FALLBACK_INGEST_ENGINE = 'flink'
COMPATIBILITY_INGRESS = 'debezium'
LOGICAL_QUERY_ARTIFACT = 'substrait.logical'
DOLPHINDB_EXECUTION_ARTIFACT = 'dolphindb.execution'
EXECUTION_ARTIFACTS = (
    'transition',
    'ingest',
    'warehouse-execution',
    'python-compute',
    'quality',
    'metadata-emission',
    'service-projection',
)
COMPUTE_ROLES = {
    'arrow': 'interchange-abi',
    'polars': 'local-external-compute',
    'ray': 'optional-distributed-python-compute',
    'dask': 'compatibility-only',
}

# ============================================================================
# Public API
# ============================================================================


@frozen
class PlatformRoleMembrane:
    """One selected framework role membrane."""

    membrane_id: str
    framework: str
    role: str
    canonical_inputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    runtime_outputs: tuple[str, ...] = field(factory=tuple, converter=tuple)
    proof_obligations: tuple[str, ...] = field(factory=tuple, converter=tuple)
    fallback_path: str = ''
    warm_alternate: str = ''
    cold_exit_substrate: str = ''
    forbidden_ownership: tuple[str, ...] = field(factory=tuple, converter=tuple)
    deletion_test: str = ''

    def to_dict(self) -> dict:
        """Return a JSON-friendly membrane projection."""
        return {
            'membrane_id': self.membrane_id,
            'framework': self.framework,
            'role': self.role,
            'canonical_inputs': list(self.canonical_inputs),
            'runtime_outputs': list(self.runtime_outputs),
            'proof_obligations': list(self.proof_obligations),
            'fallback_path': self.fallback_path,
            'warm_alternate': self.warm_alternate,
            'cold_exit_substrate': self.cold_exit_substrate,
            'forbidden_ownership': list(self.forbidden_ownership),
            'deletion_test': self.deletion_test,
        }


def quant_platform_role_membranes() -> tuple[PlatformRoleMembrane, ...]:
    """Return role membranes for selected target frameworks."""
    return (
        PlatformRoleMembrane(
            membrane_id='membrane.data.ingest.seatunnel',
            framework=PRIMARY_INGEST,
            role='primary-ingest-cdc',
            canonical_inputs=('PipelineSpec', 'DatasetContract', 'ConnectorProfile'),
            runtime_outputs=('seatunnel.plan', 'ingest.evidence'),
            proof_obligations=('engine-profile-selected', 'replay-or-parity-evidence'),
            fallback_path='repo-owned ingest plan remains serializable',
            warm_alternate=FALLBACK_INGEST_ENGINE,
            cold_exit_substrate='connector manifest plus transition plan artifacts',
            forbidden_ownership=('dataset-semantics', 'pipeline-semantics', 'python-epoch-truth'),
            deletion_test='SeaTunnel plans can be regenerated from repo-owned artifacts.',
        ),
        PlatformRoleMembrane(
            membrane_id='membrane.data.warehouse.dolphindb',
            framework=PRIMARY_WAREHOUSE,
            role='primary-warehouse-system-of-record',
            canonical_inputs=('WarehouseExecutionArtifact', 'DatasetContract'),
            runtime_outputs=('dolphindb.script', 'warehouse.evidence'),
            proof_obligations=('native-script-rendered', 'schema-contract-validated'),
            fallback_path='archive or replay surfaces remain outside primary SoR',
            warm_alternate='file-archive-replay',
            cold_exit_substrate='dataset contracts plus exported table manifests',
            forbidden_ownership=('semantic-ir', 'query-logical-artifact', 'lineage-truth'),
            deletion_test='DolphinDB scripts are replaceable from execution artifacts.',
        ),
        PlatformRoleMembrane(
            membrane_id='membrane.governance.catalog.openmetadata',
            framework='openmetadata',
            role='metadata-governance-plane',
            canonical_inputs=('DatasetContract', 'LineageEvent', 'QualityEvidence'),
            runtime_outputs=('openmetadata.table-payload', 'metadata.evidence'),
            proof_obligations=('payload-normalized', 'emit-method-resolved'),
            fallback_path='repo-owned metadata payloads remain persisted as evidence',
            warm_alternate='local metadata manifest',
            cold_exit_substrate='metadata payload bundle',
            forbidden_ownership=('dataset-identity', 'quality-truth', 'execution-ir'),
            deletion_test='OpenMetadata payloads replay from repo-owned metadata manifests.',
        ),
        PlatformRoleMembrane(
            membrane_id='membrane.compute.local.polars',
            framework='polars',
            role='local-external-python-compute',
            canonical_inputs=('ArrowTable', 'PythonComputeArtifact'),
            runtime_outputs=('python-compute.evidence',),
            proof_obligations=('arrow-abi-preserved', 'bounded-compute-role'),
            fallback_path='DolphinDB-native or repo-local Python fallback',
            warm_alternate='dolphindb-native-compute',
            cold_exit_substrate='Arrow interchange artifact',
            forbidden_ownership=('warehouse-state', 'pipeline-semantics', 'scheduler-semantics'),
            deletion_test='Polars compute can be disabled without losing warehouse state.',
        ),
    )


@frozen
class QuantPlatformTargetArchitecture:
    """Selected quant platform target contract."""

    target_id: str = 'quant-platform.python312.target'
    python_floor: str = PYTHON_TARGET_FLOOR
    primary_warehouse: str = PRIMARY_WAREHOUSE
    primary_system_of_record: str = PRIMARY_WAREHOUSE
    primary_ingest: str = PRIMARY_INGEST
    default_ingest_engine: str = DEFAULT_INGEST_ENGINE
    fallback_ingest_engine: str = FALLBACK_INGEST_ENGINE
    compatibility_ingress: str = COMPATIBILITY_INGRESS
    compute_roles: Mapping[str, str] = field(factory=lambda: dict(COMPUTE_ROLES))
    execution_artifacts: tuple[str, ...] = EXECUTION_ARTIFACTS
    logical_query_artifact: str = LOGICAL_QUERY_ARTIFACT
    warehouse_execution_artifact: str = DOLPHINDB_EXECUTION_ARTIFACT
    role_membranes: tuple[PlatformRoleMembrane, ...] = field(factory=tuple, converter=tuple)

    def __attrs_post_init__(self) -> None:
        """Install the default role membranes when omitted."""
        if not self.role_membranes:
            object.__setattr__(self, 'role_membranes', quant_platform_role_membranes())

    def to_dict(self) -> dict:
        """Return a JSON-friendly architecture projection."""
        return {
            'schema_version': QUANT_TARGET_ARCHITECTURE_SCHEMA_VERSION,
            'target_id': self.target_id,
            'python_floor': self.python_floor,
            'primary_warehouse': self.primary_warehouse,
            'primary_system_of_record': self.primary_system_of_record,
            'primary_ingest': self.primary_ingest,
            'ingest_engine_policy': {
                'default': self.default_ingest_engine,
                'fallback': self.fallback_ingest_engine,
                'compatibility_ingress': self.compatibility_ingress,
            },
            'compute_roles': dict(self.compute_roles),
            'execution_artifacts': list(self.execution_artifacts),
            'query_boundary': {
                'logical_artifact': self.logical_query_artifact,
                'warehouse_execution_artifact': self.warehouse_execution_artifact,
            },
            'role_membranes': [membrane.to_dict() for membrane in self.role_membranes],
            'support_claim': 'target-contract-only',
        }


def quant_platform_target_architecture() -> QuantPlatformTargetArchitecture:
    """Return the selected Python 3.12+ quant platform target contract."""
    return QuantPlatformTargetArchitecture()


def validate_quant_platform_target_architecture(
    target: QuantPlatformTargetArchitecture,
) -> tuple[str, ...]:
    """Return validation issues for one target architecture contract."""
    issues = list(_target_plane_issues(target))
    issues.extend(_compute_role_issues(target))
    issues.extend(_query_boundary_issues(target))
    issues.extend(_execution_artifact_issues(target))
    issues.extend(_role_membrane_issues(target))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _target_plane_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if target.python_floor != PYTHON_TARGET_FLOOR:
        issues.append('python floor must be >=3.12')
    if target.primary_warehouse != PRIMARY_WAREHOUSE:
        issues.append('DolphinDB must be the primary warehouse')
    if target.primary_system_of_record != target.primary_warehouse:
        issues.append('primary system of record must match primary warehouse')
    if target.primary_ingest != PRIMARY_INGEST:
        issues.append('SeaTunnel must be the primary ingest plane')
    if target.default_ingest_engine != DEFAULT_INGEST_ENGINE:
        issues.append('SeaTunnel Zeta must be the default ingest engine')
    if target.fallback_ingest_engine != FALLBACK_INGEST_ENGINE:
        issues.append('Flink must be the bounded ingest fallback')
    return tuple(issues)


def _compute_role_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if target.compute_roles.get('arrow') != 'interchange-abi':
        issues.append('Arrow must remain the interchange ABI')
    if target.compute_roles.get('dask') != 'compatibility-only':
        issues.append('Dask must remain compatibility-only')
    return tuple(issues)


def _query_boundary_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    if target.logical_query_artifact != LOGICAL_QUERY_ARTIFACT:
        issues.append('Substrait must remain a logical query artifact')
    if target.warehouse_execution_artifact != DOLPHINDB_EXECUTION_ARTIFACT:
        issues.append('DolphinDB execution must use DolphinDB-native artifacts')
    return tuple(issues)


def _execution_artifact_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    missing_artifacts = set(EXECUTION_ARTIFACTS) - set(target.execution_artifacts)
    if not missing_artifacts:
        return ()
    return ('missing execution artifacts: {}'.format(','.join(sorted(missing_artifacts))),)


def _role_membrane_issues(target: QuantPlatformTargetArchitecture) -> tuple[str, ...]:
    issues = []
    for membrane in target.role_membranes:
        if not membrane.deletion_test:
            issues.append(f'{membrane.membrane_id} missing deletion test')
        if not membrane.forbidden_ownership:
            issues.append(f'{membrane.membrane_id} missing forbidden ownership')
    return tuple(issues)
