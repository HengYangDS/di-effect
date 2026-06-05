"""Terminal architecture IR taxonomy rows.

Responsibility: expose the terminal BP-034 IR-family row set.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no validation, provider execution, lowering, or runtime activation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.ir.families import IRFamily

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_IR_FAMILIES = (
    'intent-ir',
    'subject-graph-ir',
    'policy-ir',
    'openspec-change-ir',
    'proof-graph-ir',
    'transition-plan-ir',
    'role-plan-ir',
    'handoff-ir',
    'chronicle-fact-ir',
    'data-source-ir',
    'dataset-ir',
    'pipeline-graph-ir',
    'query-ir',
    'execution-ir',
    'feature-ir',
    'label-ir',
    'training-ir',
    'model-ir',
    'backtest-ir',
    'signal-ir',
    'portfolio-risk-ir',
    'service-boundary-ir',
    'carrier-publication-ir',
    'native-hot-path-ir',
    'evidence-ir',
)

# ============================================================================
# Public API
# ============================================================================


def terminal_ir_families() -> tuple[IRFamily, ...]:
    """Return the terminal IR-family contract set."""
    return (
        IRFamily(
            family_id='intent-ir',
            rail='system',
            owns='clarified intent, assumptions, ambiguity, and subject hints',
            allowed_backends=('chat-importer', 'issue-adapter', 'mcp-trigger', 'schedule-trigger'),
            forbidden_ownership=('hidden-agent-memory', 'provider-session-state'),
        ),
        IRFamily(
            family_id='subject-graph-ir',
            rail='system',
            owns='subject owners, proof closures, and dependency edges',
            allowed_backends=('repo-scanner', 'pants-target-graph', 'semantic-graph-projection'),
            forbidden_ownership=('filesystem-search-as-truth', 'provider-native-project-graph'),
        ),
        IRFamily(
            family_id='policy-ir',
            rail='system',
            owns='small predicates and guardrails',
            allowed_backends=('cel', 'bounded-python', 'opa-perimeter'),
            forbidden_ownership=('provider-native-policy-core',),
        ),
        IRFamily(
            family_id='openspec-change-ir',
            rail='system',
            owns='normative change deltas and acceptance examples',
            allowed_backends=('openspec-cli', 'docs-projection'),
            forbidden_ownership=('alternate-sdd-lifecycle-owner',),
        ),
        IRFamily(
            family_id='proof-graph-ir',
            rail='system',
            owns='changed-scope proof, target selection, and proof seeds',
            allowed_backends=('pants', 'pytest', 'ruff', 'type-gates', 'hypothesis', 'benches'),
            forbidden_ownership=('ad-hoc-shell-selection',),
        ),
        IRFamily(
            family_id='transition-plan-ir',
            rail='system',
            owns='ordered governed transitions with proof and rollback policy',
            allowed_backends=('di-effect', 'temporal', 'dagger'),
            forbidden_ownership=('workflow-engine-state', 'ci-yaml-as-semantic-truth'),
        ),
        IRFamily(
            family_id='role-plan-ir',
            rail='system',
            owns='collaboration roles, leases, allowed paths, and stop conditions',
            allowed_backends=('mcp', 'hosted-agents', 'local-agents'),
            forbidden_ownership=('agent-framework-memory',),
        ),
        IRFamily(
            family_id='handoff-ir',
            rail='system',
            owns='continuation packets and residuals',
            allowed_backends=('capsules', 'workcells', 'agent-packets'),
            forbidden_ownership=('prose-only-handoff',),
        ),
        IRFamily(
            family_id='chronicle-fact-ir',
            rail='system',
            owns='accepted facts and evolution signals',
            allowed_backends=('chronicle-store', 'projections'),
            forbidden_ownership=('log-sink-as-fact', 'trace-ui-as-fact'),
        ),
        IRFamily(
            family_id='data-source-ir',
            rail='capability',
            owns='source identity, license, SLA, and connectivity',
            allowed_backends=('seatunnel', 'jdbc', 'api', 'ftp-sftp', 'cdc-bridges'),
            forbidden_ownership=('connector-config-as-authority',),
        ),
        IRFamily(
            family_id='dataset-ir',
            rail='capability',
            owns='dataset identity, schema, PIT, freshness, and quality',
            allowed_backends=('dolphindb', 'parquet', 'iceberg-bridge', 'openmetadata-projection'),
            forbidden_ownership=('warehouse-table-as-only-truth',),
        ),
        IRFamily(
            family_id='pipeline-graph-ir',
            rail='capability',
            owns='data topology and step dependencies',
            allowed_backends=('seatunnel', 'temporal', 'dagger', 'projection-dags'),
            forbidden_ownership=('scheduler-dag-as-authority',),
        ),
        IRFamily(
            family_id='query-ir',
            rail='capability',
            owns='relational intent inside a pipeline segment',
            allowed_backends=(
                'ibis',
                'substrait',
                'sqlglot',
                'duckdb',
                'datafusion',
                'dolphindb-sql-script',
            ),
            forbidden_ownership=('universal-query-ir-as-all-ir',),
        ),
        IRFamily(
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
        IRFamily(
            family_id='feature-ir',
            rail='capability',
            owns='feature identity, PIT join, lag, window, and null policy',
            allowed_backends=('feast-projection', 'polars', 'dolphindb', 'python-compute', 'rust'),
            forbidden_ownership=('feature-store-as-authority',),
        ),
        IRFamily(
            family_id='label-ir',
            rail='capability',
            owns='target definition, horizon, and leakage guard',
            allowed_backends=('local-compute', 'dolphindb', 'ml-tool-projections'),
            forbidden_ownership=('notebook-output-as-authority',),
        ),
        IRFamily(
            family_id='training-ir',
            rail='capability',
            owns='training data, algorithm, seed, and resources',
            allowed_backends=('scikit-learn', 'xgboost', 'lightgbm', 'pytorch', 'ray'),
            forbidden_ownership=('ml-registry-lifecycle-truth',),
        ),
        IRFamily(
            family_id='model-ir',
            rail='capability',
            owns='model artifact, metrics, model card, and promotion rule',
            allowed_backends=('mlflow', 'wandb', 'registry-projections', 'kserve', 'bentoml'),
            forbidden_ownership=('registry-state-as-authority',),
        ),
        IRFamily(
            family_id='backtest-ir',
            rail='capability',
            owns='universe, calendar, costs, slippage, and constraints',
            allowed_backends=(
                'vectorbt',
                'backtrader',
                'zipline-like-engines',
                'custom-rust-python-kernels',
            ),
            forbidden_ownership=('engine-specific-backtest-semantics',),
        ),
        IRFamily(
            family_id='signal-ir',
            rail='capability',
            owns='signal meaning, freshness, and confidence',
            allowed_backends=('serving-adapters', 'mcp-tools', 'apis'),
            forbidden_ownership=('service-payload-as-authority',),
        ),
        IRFamily(
            family_id='portfolio-risk-ir',
            rail='capability',
            owns='allocation, risk, compliance, and stress constraints',
            allowed_backends=('risk-engines', 'dolphindb', 'python-compute', 'rust'),
            forbidden_ownership=('broker-or-oms-as-authority',),
        ),
        IRFamily(
            family_id='service-boundary-ir',
            rail='capability',
            owns='API, SDK, MCP, gRPC, HTTP, and Flight SQL boundary',
            allowed_backends=('smithy', 'typespec', 'openapi', 'buf-protobuf', 'grpc'),
            forbidden_ownership=('transport-schema-as-authority',),
        ),
        IRFamily(
            family_id='carrier-publication-ir',
            rail='capability',
            owns='file and protocol publication contract for portable carriers',
            allowed_backends=(
                'arrow',
                'parquet',
                'zarr-v3',
                'icechunk',
                'safetensors',
                'arrow-ipc',
                'flight-sql',
            ),
            forbidden_ownership=('carrier-format-as-semantic-owner',),
        ),
        IRFamily(
            family_id='native-hot-path-ir',
            rail='capability',
            owns='layout, dtype, update epoch, memory sharing, and publication fences',
            allowed_backends=(
                'rust-mmap',
                'shared-memory',
                'numpy-memmap',
                'arrow-ipc-mmap',
                'safetensors',
            ),
            forbidden_ownership=('raw-file-convention', 'unfenced-shared-mutation'),
        ),
        IRFamily(
            family_id='evidence-ir',
            rail='shared',
            owns='lineage, telemetry, quality, provenance, and replay refs',
            allowed_backends=(
                'openlineage',
                'opentelemetry',
                'openmetadata',
                'great-expectations-probe',
                'soda-probe',
                'pandera-probe',
                'repo-evidence-store',
            ),
            forbidden_ownership=('dashboard-state-as-fact', 'provider-log-as-chronicle'),
        ),
    )
