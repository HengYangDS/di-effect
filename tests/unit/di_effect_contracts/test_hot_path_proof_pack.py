"""Tests for native hot-path proof-pack contracts."""

# ============================================================================
# Imports
# ============================================================================

from attrs import evolve

from di_effect_contracts.repo.artifacts.envelopes import build_artifact_envelope
from di_effect_contracts.repo.artifacts.envelopes import build_artifact_source_map
from di_effect_contracts.repo.proofs.hot_path.policy.validation import (
    validate_native_hot_path_proof_pack,
)
from di_effect_contracts.repo.proofs.hot_path.records.carriers import HotPathCarrierDecision
from di_effect_contracts.repo.proofs.hot_path.records.carriers import (
    build_hot_path_carrier_decision,
)
from di_effect_contracts.repo.proofs.hot_path.records.matrices import (
    build_hot_path_benchmark_observation,
)
from di_effect_contracts.repo.proofs.hot_path.records.matrices import (
    build_hot_path_representative_shape,
)
from di_effect_contracts.repo.proofs.hot_path.records.packs import NativeHotPathProofPack
from di_effect_contracts.repo.proofs.hot_path.records.packs import build_native_hot_path_proof_pack
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_PROOF_SUPPORT_CLAIM
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_PUBLICATION_FLOW
from di_effect_contracts.repo.proofs.hot_path.shared.constants import (
    NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _valid_proof_pack() -> NativeHotPathProofPack:
    envelope = build_artifact_envelope(
        artifact_kind='NativeHotPathProofPack',
        owner_refs=('data-platform', 'NativeHotPathIR'),
        subject_refs=('terminal.native-hot-path',),
        artifact_refs=('artifact.native-hot-path.proof-pack',),
        proof_refs=('proof.native-hot-path.role-split',),
        evidence_refs=('local-poc:/tmp/native-hot-path.json',),
        chronicle_refs=('chronicle.native-hot-path.role-split',),
        token_budget_note='bounded refs only',
        source_map=build_artifact_source_map(
            source_refs=('docs/operations/blueprint/bp-034.md',),
            derived_refs=('di_effect_contracts.repo.proofs.hot_path',),
            normalized_hash='hash.native-hot-path.test',
        ),
    )
    return build_native_hot_path_proof_pack(
        proof_pack_id='native-hot-path.test',
        subject_ref='terminal.native-hot-path',
        alpha_consumer_count=32,
        poc_refs=('local-poc:/tmp/native-hot-path.json',),
        representative_shapes=(
            build_hot_path_representative_shape(
                shape_id='shape.small',
                shape=(240, 6000),
                dtype='float64',
                readers=8,
                reps_per_reader=5,
                source_ref='local-poc:/tmp/native-hot-path.json',
            ),
        ),
        benchmark_observations=(
            build_hot_path_benchmark_observation(
                benchmark_id='bench.small.npy-open-memmap',
                shape_id='shape.small',
                carrier_id='carrier.npy-open-memmap',
                access_pattern='multi-reader-row-copy',
                logical_read_mb_per_wall_s=1000.0,
                source_ref='local-poc:/tmp/native-hot-path.json',
                interpretation='local relative benchmark evidence',
            ),
        ),
        carrier_decisions=_valid_carrier_decisions(),
        envelope=envelope,
        unsupported_runtime_claims={
            'provider_execution': False,
            'target_backend_execution': False,
        },
        conclusions=('carrier-role-split',),
    )


def _valid_carrier_decisions() -> tuple[HotPathCarrierDecision, ...]:
    common_refs = ('NativeHotPathIR', 'HotMatrixPublication')
    return (
        build_hot_path_carrier_decision(
            carrier_id='carrier.raw-memmap',
            carrier='raw numpy.memmap',
            boundary='mutable same-host dense ndarray projection',
            selected_role='raw mmap baseline',
            same_host_memory_mapping=True,
            mutable=True,
            inline_metadata=False,
            strict_memmap_replacement=False,
            strengths=('true-os-mmap',),
            limitations=('external-contract-required',),
            required_publication_refs=common_refs,
            deletion_test='replace raw carrier behind publication contract',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.npy-open-memmap',
            carrier='.npy open_memmap',
            boundary='mutable same-host dense ndarray projection',
            selected_role='mmap baseline with shape dtype header',
            same_host_memory_mapping=True,
            mutable=True,
            inline_metadata=False,
            strict_memmap_replacement=False,
            strengths=('true-os-mmap',),
            limitations=('domain-contract-external',),
            required_publication_refs=common_refs,
            deletion_test='replace npy carrier behind publication contract',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.rust-mmap-shared-memory',
            carrier='Rust mmap or shared memory',
            boundary='native hot path',
            selected_role='native handler after proof',
            same_host_memory_mapping=True,
            mutable=True,
            inline_metadata=False,
            strict_memmap_replacement=False,
            strengths=('native-fence-control',),
            limitations=('requires-parity-proof',),
            required_publication_refs=common_refs,
            deletion_test='remove Rust handler while Python handler remains',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.safetensors',
            carrier='safetensors',
            boundary='immutable tensor snapshot',
            selected_role='readonly tensor bundle',
            same_host_memory_mapping=False,
            mutable=False,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('inline-metadata',),
            limitations=('not-in-place-writer',),
            required_publication_refs=('CarrierPublicationIR',),
            deletion_test='regenerate snapshot from publication manifest',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.arrow-ipc-mmap',
            carrier='Arrow IPC mmap',
            boundary='tabular columnar handoff',
            selected_role='columnar ABI',
            same_host_memory_mapping=True,
            mutable=False,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('schema-rich-abi',),
            limitations=('not-natural-ndarray-layout',),
            required_publication_refs=('CarrierPublicationIR',),
            deletion_test='regenerate Arrow handoff from publication contract',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.zarr-v3',
            carrier='Zarr v3',
            boundary='durable governed N-D array publication',
            selected_role='chunked tensor artifact',
            same_host_memory_mapping=False,
            mutable=True,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('chunk-grid',),
            limitations=('not-true-os-mmap',),
            required_publication_refs=('CarrierPublicationIR',),
            deletion_test='replace Zarr carrier without changing ArrayContract',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.icechunk',
            carrier='Icechunk',
            boundary='versioned object-store array evolution',
            selected_role='future versioned array backend',
            same_host_memory_mapping=False,
            mutable=True,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('versioned-chunks',),
            limitations=('requires-activation-gate',),
            required_publication_refs=('CarrierPublicationIR',),
            deletion_test='remove Icechunk while Zarr-compatible publication remains',
        ),
        build_hot_path_carrier_decision(
            carrier_id='carrier.parquet-iceberg',
            carrier='Parquet and Iceberg',
            boundary='durable tabular archive',
            selected_role='cold exit bridge',
            same_host_memory_mapping=False,
            mutable=False,
            inline_metadata=True,
            strict_memmap_replacement=False,
            strengths=('durable-tabular-archive',),
            limitations=('not-hot-mutable-array-carrier',),
            required_publication_refs=('CarrierPublicationIR',),
            deletion_test='rebuild archive from governed publication artifacts',
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_native_hot_path_proof_pack_projects_role_split_contract() -> None:
    proof_pack = _valid_proof_pack()

    assert validate_native_hot_path_proof_pack(proof_pack) == ()
    payload = proof_pack.to_dict()
    assert payload['schema_version'] == NATIVE_HOT_PATH_PROOF_PACK_SCHEMA_VERSION
    assert payload['support_claim'] == HOT_PATH_PROOF_SUPPORT_CLAIM
    assert payload['alpha_consumer_count'] == 32
    assert payload['publication_contract']['lowering_flow'] == list(HOT_PATH_PUBLICATION_FLOW)

    carrier_rows = {row['carrier_id']: row for row in payload['carrier_decisions']}
    assert carrier_rows['carrier.raw-memmap']['same_host_memory_mapping'] is True
    assert carrier_rows['carrier.npy-open-memmap']['same_host_memory_mapping'] is True
    assert carrier_rows['carrier.rust-mmap-shared-memory']['same_host_memory_mapping'] is True
    assert carrier_rows['carrier.zarr-v3']['strict_memmap_replacement'] is False
    assert carrier_rows['carrier.zarr-v3']['inline_metadata'] is True
    assert carrier_rows['carrier.safetensors']['mutable'] is False
    assert carrier_rows['carrier.arrow-ipc-mmap']['inline_metadata'] is True


def test_native_hot_path_proof_pack_rejects_zarr_as_strict_memmap_replacement() -> None:
    proof_pack = _valid_proof_pack()
    carrier_decisions = tuple(
        evolve(row, strict_memmap_replacement=True) if row.carrier_id == 'carrier.zarr-v3' else row
        for row in proof_pack.carrier_decisions
    )

    assert validate_native_hot_path_proof_pack(
        evolve(proof_pack, carrier_decisions=carrier_decisions)
    ) == ('carrier.zarr-v3 must not be treated as a strict memmap replacement',)


def test_native_hot_path_proof_pack_rejects_runtime_support_overclaim() -> None:
    proof_pack = evolve(
        _valid_proof_pack(),
        unsupported_runtime_claims={'rust_hot_path_runtime': True},
    )

    assert validate_native_hot_path_proof_pack(proof_pack) == (
        'native-hot-path.test unsupported runtime claim must remain false: rust_hot_path_runtime',
    )


def test_native_hot_path_proof_pack_rejects_missing_carrier_role() -> None:
    proof_pack = _valid_proof_pack()
    proof_pack = evolve(
        proof_pack,
        carrier_decisions=tuple(
            row for row in proof_pack.carrier_decisions if row.carrier_id != 'carrier.icechunk'
        ),
    )

    assert validate_native_hot_path_proof_pack(proof_pack) == (
        'missing native hot-path carriers: carrier.icechunk',
    )
