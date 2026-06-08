"""Native hot-path proof-pack constants.

Responsibility: define schema ids, support claims, publication flow, and required carrier ids.
Usage: import from native hot-path proof models, validation, and tests.
Boundary: constants only; no validation, provider execution, IO, or mutation.
"""

# ============================================================================
# Types and Constants
# ============================================================================

NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION = 'di-effect.native-hot-path-proof-pack.v1'
HOT_PATH_SHAPE_SCHEMA_VERSION = 'di-effect.hot-path-representative-shape.v1'
HOT_PATH_BENCHMARK_SCHEMA_VERSION = 'di-effect.hot-path-benchmark-observation.v1'
HOT_PATH_CARRIER_DECISION_SCHEMA_VERSION = 'di-effect.hot-path-carrier-decision.v1'
HOT_PATH_CONSUMER_OBSERVATION_SCHEMA_VERSION = 'di-effect.hot-path-consumer-observation.v1'
HOT_PATH_CARRIER_CANDIDATE_EVALUATION_SCHEMA_VERSION = (
    'di-effect.hot-path-carrier-candidate-evaluation.v1'
)
HOT_PATH_PUBLICATION_CONTRACT_SCHEMA_VERSION = 'di-effect.hot-path-publication-contract.v1'
HOT_PATH_PROOF_SUPPORT_CLAIM = 'target-proof-only'
HOT_PATH_PUBLICATION_FLOW = (
    'NativeHotPathIR',
    'HotMatrixPublication',
    'epoch manifest',
    'carrier-specific payload',
    'fence or atomic swap protocol',
    'EvidenceBundle',
    'ChronicleFact',
)
HOT_PATH_PUBLICATION_REQUIRED_FIELDS = (
    'subject_id',
    'contract_hash',
    'shape',
    'dtype',
    'order',
    'dimensions',
    'symbol_calendar_version',
    'epoch',
    'writer_id',
    'update_mode',
    'fence_strategy',
    'atomic_publish_rule',
    'content_hash_or_chunk_hash',
    'reader_compatibility',
    'freshness_window',
    'stale_read_policy',
    'evidence_refs',
)
HOT_PATH_REFRESH_GUARDS = (
    'sequence-lock-or-read-copy-update',
    'metadata-drift-proof',
    'partial-refresh-consistency-proof',
    'carrier-replacement-drill',
)
HOT_PATH_EVIDENCE_OUTPUTS = (
    'refresh-evidence',
    'validation-evidence',
    'consumer-replay-evidence',
    'chronicle-fact-ref',
)
REQUIRED_HOT_PATH_CARRIER_IDS = (
    'carrier.raw-memmap',
    'carrier.npy-open-memmap',
    'carrier.rust-mmap-shared-memory',
    'carrier.safetensors',
    'carrier.arrow-ipc-mmap',
    'carrier.zarr-v3',
    'carrier.icechunk',
    'carrier.parquet-iceberg',
)
