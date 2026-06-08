"""Terminal native hot-path proof-pack rows.

Responsibility: expose BP-034 hot-path carrier role-split proof records.
Usage: import from terminal architecture contract builders and tests.
Boundary: row selection only; no benchmark execution, provider IO, native runtime, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_contracts.repo.artifacts.envelopes import ArtifactEnvelope
from di_effect_contracts.repo.artifacts.envelopes import build_artifact_envelope
from di_effect_contracts.repo.artifacts.envelopes import build_artifact_source_map
from di_effect_contracts.repo.proofs.hot_path.records.candidate_evaluations import (
    HotPathCarrierCandidateEvaluation,
)
from di_effect_contracts.repo.proofs.hot_path.records.candidate_evaluations import (
    build_hot_path_carrier_candidate_evaluation,
)
from di_effect_contracts.repo.proofs.hot_path.records.carriers import HotPathCarrierDecision
from di_effect_contracts.repo.proofs.hot_path.records.carriers import (
    build_hot_path_carrier_decision,
)
from di_effect_contracts.repo.proofs.hot_path.records.consumer_observations import (
    HotPathConsumerObservation,
)
from di_effect_contracts.repo.proofs.hot_path.records.consumer_observations import (
    build_hot_path_consumer_observation,
)
from di_effect_contracts.repo.proofs.hot_path.records.matrices import HotPathBenchmarkObservation
from di_effect_contracts.repo.proofs.hot_path.records.matrices import HotPathRepresentativeShape
from di_effect_contracts.repo.proofs.hot_path.records.matrices import (
    build_hot_path_benchmark_observation,
)
from di_effect_contracts.repo.proofs.hot_path.records.matrices import (
    build_hot_path_representative_shape,
)
from di_effect_contracts.repo.proofs.hot_path.records.packs import NativeHotPathProofPack
from di_effect_contracts.repo.proofs.hot_path.records.packs import build_native_hot_path_proof_pack
from di_effect_contracts.repo.proofs.hot_path.records.publication import HotPathPublicationContract
from di_effect_contracts.repo.proofs.hot_path.records.publication import (
    build_hot_path_publication_contract,
)

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_TERMINAL_HOT_PATH_PROOF_PACKS = ('native-hot-path.alpha-publication-role-split',)
TERMINAL_HOT_PATH_POC_REFS = (
    'local-poc:/tmp/di-effect-framework-poc/results/alphasim_intraday_mmap_zarr_poc.json',
    'local-poc:/tmp/di-effect-framework-poc/results/alphasim_intraday_mmap_zarr_poc_large.json',
    'local-poc:/tmp/di-effect-framework-poc/results/memmap_upper_replacement_candidates.json',
    'local-poc:/tmp/di-effect-framework-poc/results/zarr_vs_numpy_memmap_semantics.json',
    'local-poc:/tmp/di-effect-hot-matrix-poc-20260608/hot_matrix_publication_micro_poc.json',
)
TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS = (
    'external-local:alphasim-dmgr/alphasimdmgr/dmgr/intra/DmgrIntervalQuoteD0.py:57',
    'external-local:alphasim-dmgr/alphasimdmgr/dmgr/cfi/feature/DmgrCFIFeatureInterval.py:100',
    'external-local:alphasim-dmgr/alphasimdmgr/utils/utilities.py:529',
    'external-local:alphasim-dmgr/alphasimdmgr/utils/utilities.py:566',
    'external-local:alphasim-dmgr/tools/comm/matrix_corr.py:55',
)
_BP034_NATIVE_HOT_PATH_REF = (
    'docs/operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md'
    '#native-hot-path-and-carrier-ruling'
)
_LOCAL_RELATIVE_EVIDENCE_NOTE = (
    'local macOS PoC evidence; use for relative role split, not production absolute throughput'
)
_AGENT_BUDGET_CONTEXT = 'bounded facts and refs only; no logs, row samples, or array chunks'
_SHAPE_SMALL = 'shape.alpha-intraday.240x6000'
_SHAPE_LARGE = 'shape.alpha-intraday.240x30000'

# ============================================================================
# Public API
# ============================================================================


def terminal_hot_path_proof_packs() -> tuple[NativeHotPathProofPack, ...]:
    """Return terminal native hot-path proof-pack records."""
    return (
        build_native_hot_path_proof_pack(
            proof_pack_id='native-hot-path.alpha-publication-role-split',
            subject_ref='terminal.native-hot-path.hot-matrix-publication',
            alpha_consumer_count=32,
            poc_refs=TERMINAL_HOT_PATH_POC_REFS,
            representative_shapes=_terminal_hot_path_shapes(),
            benchmark_observations=_terminal_hot_path_benchmark_observations(),
            carrier_decisions=_terminal_hot_path_carrier_decisions(),
            publication_contract=_terminal_hot_path_publication_contract(),
            envelope=_terminal_hot_path_envelope(),
            unsupported_runtime_claims={
                'provider_execution': False,
                'target_backend_execution': False,
                'rust_hot_path_runtime': False,
                'zarr_as_strict_memmap_replacement': False,
                'arrow_or_safetensors_as_mutable_ndarray_authority': False,
                'benchmark_as_production_sla': False,
            },
            conclusions=(
                'zarr-is-not-strict-memmap-superset-for-same-host-dense-mutable-alpha-readers',
                'governed-publication-contract-is-upper-replacement-for-ad-hoc-memmap',
                'alphasim-dmgr-consumers-prove-shape-dtype-universe-and-epoch-need-a-manifest',
                'carrier-roles-are-non-overlapping-and-selected-by-boundary',
                'native-hot-path-proof-pack-is-target-proof-only-not-runtime-support',
                'benchmark-values-are-local-relative-evidence-not-production-sla',
            ),
        ),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _terminal_hot_path_shapes() -> tuple[HotPathRepresentativeShape, ...]:
    return (
        build_hot_path_representative_shape(
            shape_id=_SHAPE_SMALL,
            shape=(240, 6000),
            dtype='float64',
            readers=8,
            reps_per_reader=5,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[0],
        ),
        build_hot_path_representative_shape(
            shape_id=_SHAPE_LARGE,
            shape=(240, 30000),
            dtype='float64',
            readers=8,
            reps_per_reader=2,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[1],
        ),
    )


def _terminal_hot_path_benchmark_observations() -> tuple[HotPathBenchmarkObservation, ...]:
    return (
        build_hot_path_benchmark_observation(
            benchmark_id='bench.small.npy-open-memmap.row-copy',
            shape_id=_SHAPE_SMALL,
            carrier_id='carrier.npy-open-memmap',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=17716.68869130819,
            logical_read_mb=460.8,
            wall_seconds=0.026009375003923196,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[0],
            interpretation='true OS mmap over .npy data region with header metadata',
        ),
        build_hot_path_benchmark_observation(
            benchmark_id='bench.small.raw-memmap.row-copy',
            shape_id=_SHAPE_SMALL,
            carrier_id='carrier.raw-memmap',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=15576.491423694644,
            logical_read_mb=460.8,
            wall_seconds=0.029583042000012938,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[0],
            interpretation='true OS mmap over contiguous raw bytes with external metadata',
        ),
        build_hot_path_benchmark_observation(
            benchmark_id='bench.small.safetensors.row-copy',
            shape_id=_SHAPE_SMALL,
            carrier_id='carrier.safetensors',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=26239.403230677774,
            logical_read_mb=460.8,
            wall_seconds=0.017561375003424473,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[0],
            interpretation='immutable lazy tensor snapshot with inline metadata',
        ),
        build_hot_path_benchmark_observation(
            benchmark_id='bench.small.zarr-v3.row-uncompressed-copy',
            shape_id=_SHAPE_SMALL,
            carrier_id='carrier.zarr-v3',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=551.4675635565667,
            logical_read_mb=460.8,
            wall_seconds=0.8355885829951148,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[0],
            interpretation='chunked row access materializes slices as ndarray copies',
        ),
        build_hot_path_benchmark_observation(
            benchmark_id='bench.large.npy-open-memmap.row-copy',
            shape_id=_SHAPE_LARGE,
            carrier_id='carrier.npy-open-memmap',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=28449.457341049358,
            logical_read_mb=921.6,
            wall_seconds=0.03239429100358393,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[1],
            interpretation='large dense row-copy OS mmap baseline',
        ),
        build_hot_path_benchmark_observation(
            benchmark_id='bench.large.raw-memmap.row-copy',
            shape_id=_SHAPE_LARGE,
            carrier_id='carrier.raw-memmap',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=30593.251141679793,
            logical_read_mb=921.6,
            wall_seconds=0.030124290999083314,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[1],
            interpretation='large dense row-copy raw mmap baseline',
        ),
        build_hot_path_benchmark_observation(
            benchmark_id='bench.large.zarr-v3.row-uncompressed-copy',
            shape_id=_SHAPE_LARGE,
            carrier_id='carrier.zarr-v3',
            access_pattern='multi-reader-row-copy',
            logical_read_mb_per_wall_s=2904.726099692753,
            logical_read_mb=921.6,
            wall_seconds=0.31727604199841153,
            source_ref=TERMINAL_HOT_PATH_POC_REFS[1],
            interpretation='large dense row-copy Zarr row chunk baseline',
        ),
    )


def _terminal_hot_path_carrier_decisions() -> tuple[HotPathCarrierDecision, ...]:
    return (
        build_hot_path_carrier_decision(
            carrier_id='carrier.raw-memmap',
            carrier='raw numpy.memmap',
            boundary='mutable same-host dense ndarray projection',
            selected_role='lowest-overhead local mmap when contract metadata is governed externally',
            same_host_memory_mapping=True,
            mutable=True,
            inline_metadata=False,
            strict_memmap_replacement=False,
            strengths=('true-os-mmap', 'contiguous-ndarray-layout', 'low-overhead-reader-sharing'),
            limitations=('semantically-opaque-raw-file', 'external-shape-dtype-contract-required'),
            required_publication_refs=('NativeHotPathIR', 'HotMatrixPublication', 'epoch-manifest'),
            deletion_test='Raw memmap can be replaced by another hot carrier without factor rewrite.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.npy-open-memmap',
            carrier='.npy open_memmap',
            boundary='mutable same-host dense ndarray projection',
            selected_role='local mmap with header-level shape and dtype metadata',
            same_host_memory_mapping=True,
            mutable=True,
            inline_metadata=False,
            strict_memmap_replacement=False,
            strengths=('true-os-mmap', 'self-describing-shape-dtype', 'numpy-interop'),
            limitations=('domain-contract-still-external', 'no-versioned-publication-boundary'),
            required_publication_refs=('NativeHotPathIR', 'HotMatrixPublication', 'epoch-manifest'),
            deletion_test='Npy memmap can be swapped behind HotMatrixPublication semantics.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.rust-mmap-shared-memory',
            carrier='Rust mmap or shared memory',
            boundary='profiled mutable same-host native hot path',
            selected_role='native handler rail after Python parity and benchmark proof',
            same_host_memory_mapping=True,
            mutable=True,
            inline_metadata=False,
            strict_memmap_replacement=False,
            strengths=('native-fence-control', 'ffi-hot-loop', 'explicit-memory-protocol'),
            limitations=('requires-rust-build-lane', 'requires-python-rust-parity-proof'),
            required_publication_refs=(
                'NativeHotPathIR',
                'HotMatrixPublication',
                'ffi-boundary-proof',
            ),
            deletion_test='Rust handler can be removed while Python carrier handler remains.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.safetensors',
            carrier='safetensors',
            boundary='immutable self-contained tensor snapshot',
            selected_role='readonly alpha input bundle with inline metadata and lazy slices',
            same_host_memory_mapping=False,
            mutable=False,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('self-contained-tensor-metadata', 'multi-tensor-bundle', 'readonly-safety'),
            limitations=('not-in-place-writer-format', 'not-mutable-refresh-protocol'),
            required_publication_refs=('CarrierPublicationIR', 'TensorArtifactContract'),
            deletion_test='Snapshot bundle can be regenerated from HotMatrixPublication manifest.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.arrow-ipc-mmap',
            carrier='Arrow IPC mmap or Feather',
            boundary='same-host tabular columnar handoff',
            selected_role='columnar ABI for table consumers and schema-preserving handoff',
            same_host_memory_mapping=True,
            mutable=False,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=(
                'schema-rich-columnar-abi',
                'memory-mapped-source',
                'cross-language-handoff',
            ),
            limitations=('not-natural-ndarray-layout', 'not-mutable-dense-alpha-matrix-owner'),
            required_publication_refs=(
                'CarrierPublicationIR',
                'SchemaContract',
                'ArtifactEnvelope',
            ),
            deletion_test='Arrow handoff can be regenerated from carrier publication contract.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.zarr-v3',
            carrier='Zarr v3',
            boundary='durable governed N-D array publication',
            selected_role='chunked tensor artifact with metadata and store portability',
            same_host_memory_mapping=False,
            mutable=True,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('chunk-grid', 'array-and-root-metadata', 'partial-chunk-io'),
            limitations=('not-true-os-mmap', 'row-slice-access-materializes-copies'),
            required_publication_refs=('CarrierPublicationIR', 'ArrayContract', 'ArtifactEnvelope'),
            deletion_test='Zarr store can be replaced without changing ArrayContract semantics.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.icechunk',
            carrier='Icechunk over Zarr',
            boundary='versioned object-store array evolution',
            selected_role='future versioned cloud/object-store tensor backend',
            same_host_memory_mapping=False,
            mutable=True,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('versioned-chunks', 'object-store-friendly', 'zarr-compatible-evolution'),
            limitations=('requires-activation-gate', 'not-same-host-mmap-substitute'),
            required_publication_refs=('CarrierPublicationIR', 'ArrayContract', 'VersionGraph'),
            deletion_test='Icechunk can be removed while Zarr-compatible publication remains.',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.parquet-iceberg',
            carrier='Parquet and Iceberg',
            boundary='durable tabular archive and lakehouse exit',
            selected_role='cold replay and hybrid-cloud table bridge when table semantics are needed',
            same_host_memory_mapping=False,
            mutable=False,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('durable-tabular-archive', 'multi-engine-exit', 'schema-evolution-boundary'),
            limitations=('not-hot-mutable-array-carrier', 'iceberg-requires-table-semantics-gate'),
            required_publication_refs=('CarrierPublicationIR', 'DatasetContract', 'SchemaContract'),
            deletion_test='Archive can be rebuilt from governed publication artifacts and manifest.',
        ),
    )


def _terminal_hot_path_publication_contract() -> HotPathPublicationContract:
    return build_hot_path_publication_contract(
        consumer_observations=_terminal_hot_path_consumer_observations(),
        carrier_candidate_evaluations=_terminal_hot_path_candidate_evaluations(),
    )


def _terminal_hot_path_consumer_observations() -> tuple[HotPathConsumerObservation, ...]:
    return (
        build_hot_path_consumer_observation(
            observation_id='consumer.alphasim-dmgr.intraday-direct-memmap',
            source_ref=TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS[0],
            observed_access='np.memmap daily intraday bin with explicit time x instrument shape',
            consumer_boundary='one writer output consumed by daily intraday matrix loader',
            metadata_authority='shape and dtype live in caller config and universe dimensions',
            refresh_boundary='reader sees payload path directly without epoch manifest',
            carrier_refs=('carrier.raw-memmap',),
            required_publication_fields=(
                'shape',
                'dtype',
                'dimensions',
                'symbol_calendar_version',
                'epoch',
                'writer_id',
                'fence_strategy',
                'atomic_publish_rule',
                'reader_compatibility',
            ),
            conclusion='raw memmap use is a carrier fact, not a complete publication contract',
        ),
        build_hot_path_consumer_observation(
            observation_id='consumer.alphasim-dmgr.cfi-feature-memmap',
            source_ref=TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS[1],
            observed_access='np.memmap feature npy payload with explicit time x instrument shape',
            consumer_boundary='feature loader maps one feature file per metric into warehouse cells',
            metadata_authority='feature names dtype and shape live outside the mapped payload',
            refresh_boundary='payload file presence gates reading without freshness policy',
            carrier_refs=('carrier.raw-memmap', 'carrier.npy-open-memmap'),
            required_publication_fields=(
                'shape',
                'dtype',
                'dimensions',
                'freshness_window',
                'stale_read_policy',
                'evidence_refs',
            ),
            conclusion='npy suffix alone does not supply domain metadata or freshness semantics',
        ),
        build_hot_path_consumer_observation(
            observation_id='consumer.alphasim-dmgr.utility-derived-shape',
            source_ref=TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS[2],
            observed_access='np.memmap file length used with universe dimensions to infer layout',
            consumer_boundary='array/event dataframe extraction over date time instrument windows',
            metadata_authority='universe dates instruments and file length derive dimensions',
            refresh_boundary='reader slices mapped payload directly after layout inference',
            carrier_refs=('carrier.raw-memmap',),
            required_publication_fields=(
                'shape',
                'dimensions',
                'symbol_calendar_version',
                'contract_hash',
                'reader_compatibility',
            ),
            conclusion='publication manifest should prevent repeated consumer-side layout inference',
        ),
        build_hot_path_consumer_observation(
            observation_id='consumer.alphasim-dmgr.matrix-corr-row-copy',
            source_ref=TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS[4],
            observed_access='np.memmap reshape then copy for dense matrix correlation',
            consumer_boundary='research utility reads dense matrices for row-window computation',
            metadata_authority='hard-coded reshape width and CLI dtype own layout knowledge',
            refresh_boundary='read-only research comparison has no writer fence or epoch boundary',
            carrier_refs=('carrier.raw-memmap',),
            required_publication_fields=(
                'shape',
                'dtype',
                'order',
                'reader_compatibility',
                'content_hash_or_chunk_hash',
            ),
            conclusion='publication should move reshape and dtype assumptions out of the utility',
        ),
        build_hot_path_consumer_observation(
            observation_id='consumer.micro-poc.atomic-manifest',
            source_ref=TERMINAL_HOT_PATH_POC_REFS[4],
            observed_access='raw memmap and np.load mmap_mode row reads plus manifest os.replace',
            consumer_boundary='local Python 3.12 NumPy micro-PoC for publication semantics',
            metadata_authority='manifest owns subject shape dtype epoch carrier and payload name',
            refresh_boundary='payload flush followed by atomic manifest replace',
            carrier_refs=('carrier.raw-memmap', 'carrier.npy-open-memmap'),
            required_publication_fields=(
                'subject_id',
                'contract_hash',
                'shape',
                'dtype',
                'epoch',
                'writer_id',
                'fence_strategy',
                'atomic_publish_rule',
            ),
            conclusion='manifest-level publication is the semantic upgrade over naked memmap',
        ),
    )


def _terminal_hot_path_candidate_evaluations() -> tuple[HotPathCarrierCandidateEvaluation, ...]:
    return (
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.raw-memmap.first-hot-carrier',
            carrier_id='carrier.raw-memmap',
            candidate_role='first same-host mutable dense ndarray carrier behind publication',
            memory_sharing_fit='strong true OS mmap and page-cache sharing',
            metadata_fit='weak alone because shape dtype dimensions and epoch need manifest',
            refresh_fit='bounded by payload flush plus atomic manifest or fence strategy',
            selected_first_hot_carrier=True,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('same-host mutable dense ndarray fanout',),
            rejected_boundaries=('durable metadata-rich array store', 'hybrid-cloud table exit'),
            required_gates=('epoch-manifest', 'partial-refresh-consistency-proof'),
            conclusion='selected as initial hot carrier only below HotMatrixPublication',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.npy-open-memmap.first-hot-carrier',
            carrier_id='carrier.npy-open-memmap',
            candidate_role='numpy-compatible mmap carrier with header shape and dtype',
            memory_sharing_fit='strong true OS mmap over npy data region',
            metadata_fit='bounded header covers array shape dtype but not domain contract',
            refresh_fit='bounded by external epoch and atomic publish policy',
            selected_first_hot_carrier=True,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('same-host mutable dense ndarray fanout',),
            rejected_boundaries=('domain metadata authority', 'object-store tensor evolution'),
            required_gates=('epoch-manifest', 'reader-compatibility-proof'),
            conclusion='useful carrier but not sufficient publication authority',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.rust-mmap.future-native-rail',
            carrier_id='carrier.rust-mmap-shared-memory',
            candidate_role='future native handler for profiled hot loops and fences',
            memory_sharing_fit='strong after Rust mmap or shared-memory parity proof',
            metadata_fit='manifest-owned metadata remains outside native handler',
            refresh_fit='requires explicit fence safety and Python boundary proof',
            selected_first_hot_carrier=False,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('profiled native hot path',),
            rejected_boundaries=('default semantic core replacement',),
            required_gates=('ffi-boundary-proof', 'benchmark-proof', 'rollback-proof'),
            conclusion='upgrade rail only after parity safety and performance evidence',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.safetensors.immutable-snapshot',
            carrier_id='carrier.safetensors',
            candidate_role='immutable tensor snapshot with inline metadata',
            memory_sharing_fit='bounded lazy readonly tensor reads, not mutable writer protocol',
            metadata_fit='strong for self-contained tensor bundle metadata',
            refresh_fit='weak for intraday in-place mutable refresh',
            selected_first_hot_carrier=False,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('same-host read-only dense tensor snapshot',),
            rejected_boundaries=('mutable intraday writer refresh',),
            required_gates=('snapshot-rebuild-proof', 'immutability-proof'),
            conclusion='snapshot carrier, not live mutable matrix publication',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.arrow-ipc.tabular-handoff',
            carrier_id='carrier.arrow-ipc-mmap',
            candidate_role='schema-rich columnar handoff and cross-engine ABI',
            memory_sharing_fit='strong for mmap columnar artifact reads',
            metadata_fit='strong for schema metadata, weak for natural ndarray layout',
            refresh_fit='bounded readonly handoff rather than mutable ndarray authority',
            selected_first_hot_carrier=False,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('same-host tabular columnar handoff',),
            rejected_boundaries=('mutable dense alpha matrix owner',),
            required_gates=('schema-roundtrip-proof', 'cross-engine-parity-proof'),
            conclusion='ABI carrier for tables, not first hot ndarray refresh carrier',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.zarr-v3.durable-array-store',
            carrier_id='carrier.zarr-v3',
            candidate_role='durable governed chunked N-D array store',
            memory_sharing_fit='weak for true OS mmap dense row fanout',
            metadata_fit='strong for array and chunk metadata below repo contract',
            refresh_fit='bounded chunk writes, not strict memmap substitute',
            selected_first_hot_carrier=False,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('durable governed N-D array publication',),
            rejected_boundaries=('same-host mutable dense ndarray fanout strict replacement',),
            required_gates=('array-contract-proof', 'chunk-policy-proof'),
            conclusion='upper replacement for hand-rolled chunked stores, not for mmap semantics',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.icechunk.versioned-array-store',
            carrier_id='carrier.icechunk',
            candidate_role='future versioned object-store array backend',
            memory_sharing_fit='weak for same-host mmap substitution',
            metadata_fit='strong after version graph and Zarr compatibility proof',
            refresh_fit='bounded object-store versioned commit semantics',
            selected_first_hot_carrier=False,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('versioned object-store array evolution',),
            rejected_boundaries=('local dense mutable alpha fanout',),
            required_gates=('version-graph-proof', 'object-store-replay-proof'),
            conclusion='cloud/versioned array evolution lane after activation',
        ),
        build_hot_path_carrier_candidate_evaluation(
            evaluation_id='candidate.parquet-iceberg.cold-exit',
            carrier_id='carrier.parquet-iceberg',
            candidate_role='durable tabular archive and lakehouse exit',
            memory_sharing_fit='weak for hot mutable ndarray readers',
            metadata_fit='strong for schema and table metadata under dataset contracts',
            refresh_fit='bounded batch or table commit rather than intraday ndarray publish',
            selected_first_hot_carrier=False,
            strict_memmap_upper_replacement=False,
            selected_boundaries=('durable tabular archive and warehouse exit',),
            rejected_boundaries=('local hot matrix refresh carrier',),
            required_gates=('cold-replay-proof', 'lakehouse-table-semantics-gate'),
            conclusion='cold exit and hybrid-cloud bridge, not alpha hot matrix carrier',
        ),
    )


def _terminal_hot_path_envelope() -> ArtifactEnvelope:
    source_map = build_artifact_source_map(
        source_refs=(
            _BP034_NATIVE_HOT_PATH_REF,
            *TERMINAL_HOT_PATH_POC_REFS,
            *TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS,
        ),
        derived_refs=(
            'di_effect_tooling.repo.architecture.runtime.terminal.hot_path_proof_pack',
            'terminal-contract:native-hot-path-proof-pack',
        ),
        normalized_hash='terminal.native-hot-path.role-split.v1',
        metadata={'evidence_posture': _LOCAL_RELATIVE_EVIDENCE_NOTE},
    )
    return build_artifact_envelope(
        artifact_kind='NativeHotPathProofPack',
        owner_refs=(
            'data-platform',
            'agent-surface-contracts',
            'NativeHotPathIR',
            'CarrierPublicationIR',
        ),
        subject_refs=('terminal.native-hot-path', 'hot-matrix-publication'),
        artifact_refs=('artifact.terminal.native-hot-path-proof-pack',),
        proof_refs=(
            'proof.native-hot-path.carrier-role-split',
            'proof.native-hot-path.alpha-reader-benchmark',
            'proof.native-hot-path.partial-refresh-consistency',
            'proof.native-hot-path.consumer-observation',
            'proof.native-hot-path.carrier-candidate-evaluation',
        ),
        evidence_refs=(*TERMINAL_HOT_PATH_POC_REFS, *TERMINAL_HOT_PATH_EXTERNAL_SOURCE_REFS),
        chronicle_refs=('chronicle.terminal.native-hot-path.role-split',),
        token_budget_note=_AGENT_BUDGET_CONTEXT,
        source_map=source_map,
        metadata={'evidence_posture': _LOCAL_RELATIVE_EVIDENCE_NOTE},
    )
