"""Native hot-path proof-pack validation.

Responsibility: validate bounded proof-pack records and carrier role decisions.
Usage: import from terminal architecture contract validation and tests.
Boundary: validation only; no benchmark execution, provider IO, carrier IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence

from di_effect_contracts.repo.artifacts.envelopes import validate_artifact_envelope
from di_effect_contracts.repo.proofs.hot_path.records.carriers import HotPathCarrierDecision
from di_effect_contracts.repo.proofs.hot_path.records.matrices import HotPathBenchmarkObservation
from di_effect_contracts.repo.proofs.hot_path.records.matrices import HotPathRepresentativeShape
from di_effect_contracts.repo.proofs.hot_path.records.packs import NativeHotPathProofPack
from di_effect_contracts.repo.proofs.hot_path.records.publication import HotPathPublicationContract
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_PROOF_SUPPORT_CLAIM
from di_effect_contracts.repo.proofs.hot_path.shared.constants import HOT_PATH_PUBLICATION_FLOW
from di_effect_contracts.repo.proofs.hot_path.shared.constants import REQUIRED_HOT_PATH_CARRIER_IDS

# ============================================================================
# Public API
# ============================================================================


def validate_native_hot_path_proof_packs(
    proof_packs: Sequence[NativeHotPathProofPack],
    *,
    required_proof_pack_ids: Sequence[str] = (),
    required_carrier_ids: Sequence[str] = REQUIRED_HOT_PATH_CARRIER_IDS,
    missing_label: str = 'native hot-path proof packs',
) -> tuple[str, ...]:
    """Return validation issues for native hot-path proof packs."""
    issues = []
    proof_pack_ids = [row.proof_pack_id for row in proof_packs]
    issues.extend(_duplicate_value_issues(proof_pack_ids, label='native hot-path proof pack'))
    missing = sorted(set(required_proof_pack_ids) - set(proof_pack_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    for row in proof_packs:
        issues.extend(
            validate_native_hot_path_proof_pack(
                row,
                required_carrier_ids=required_carrier_ids,
            )
        )
    return tuple(issues)


def validate_native_hot_path_proof_pack(
    proof_pack: NativeHotPathProofPack,
    *,
    required_carrier_ids: Sequence[str] = REQUIRED_HOT_PATH_CARRIER_IDS,
) -> tuple[str, ...]:
    """Return validation issues for one native hot-path proof pack."""
    issues = []
    issues.extend(_validate_hot_path_proof_pack_header(proof_pack))
    issues.extend(_validate_hot_path_proof_pack_collections(proof_pack))
    issues.extend(validate_hot_path_publication_contract(proof_pack.publication_contract))
    issues.extend(_validate_hot_path_shapes(proof_pack.representative_shapes))
    issues.extend(
        _validate_hot_path_benchmarks(
            proof_pack.benchmark_observations,
            shape_ids={row.shape_id for row in proof_pack.representative_shapes},
            carrier_ids={row.carrier_id for row in proof_pack.carrier_decisions},
        )
    )
    issues.extend(
        _validate_hot_path_carrier_decisions(
            proof_pack.carrier_decisions,
            required_carrier_ids=required_carrier_ids,
        )
    )
    issues.extend(_validate_unsupported_runtime_claims(proof_pack))
    if proof_pack.envelope is None:
        issues.append(f'{proof_pack.proof_pack_id} missing artifact envelope')
    else:
        issues.extend(validate_artifact_envelope(proof_pack.envelope))
    return tuple(issues)


def validate_hot_path_publication_contract(
    contract: HotPathPublicationContract,
) -> tuple[str, ...]:
    """Return validation issues for a hot-path publication contract."""
    issues = []
    if not contract.contract_id:
        issues.append('hot-path publication contract missing contract_id')
    if contract.lowering_flow != HOT_PATH_PUBLICATION_FLOW:
        issues.append('hot-path publication contract must preserve the terminal lowering flow')
    for field_name, value in {
        'required_fields': contract.required_fields,
        'refresh_guards': contract.refresh_guards,
        'evidence_outputs': contract.evidence_outputs,
    }.items():
        if not value:
            issues.append(f'hot-path publication contract missing {field_name}')
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_hot_path_proof_pack_header(
    proof_pack: NativeHotPathProofPack,
) -> tuple[str, ...]:
    issues = []
    required_text = {
        'proof_pack_id': proof_pack.proof_pack_id,
        'subject_ref': proof_pack.subject_ref,
        'support_claim': proof_pack.support_claim,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(
                f'{proof_pack.proof_pack_id or "hot-path-proof.unresolved"} missing {field_name}'
            )
    if proof_pack.support_claim != HOT_PATH_PROOF_SUPPORT_CLAIM:
        issues.append(
            f'{proof_pack.proof_pack_id} support claim must be {HOT_PATH_PROOF_SUPPORT_CLAIM}'
        )
    if proof_pack.alpha_consumer_count <= 0:
        issues.append(f'{proof_pack.proof_pack_id} missing positive alpha_consumer_count')
    return tuple(issues)


def _validate_hot_path_proof_pack_collections(
    proof_pack: NativeHotPathProofPack,
) -> tuple[str, ...]:
    issues = []
    required_sequences = {
        'poc_refs': proof_pack.poc_refs,
        'representative_shapes': proof_pack.representative_shapes,
        'benchmark_observations': proof_pack.benchmark_observations,
        'carrier_decisions': proof_pack.carrier_decisions,
        'conclusions': proof_pack.conclusions,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{proof_pack.proof_pack_id} missing {field_name}')
    return tuple(issues)


def _validate_hot_path_shapes(
    shapes: Sequence[HotPathRepresentativeShape],
) -> tuple[str, ...]:
    issues = []
    shape_ids = [row.shape_id for row in shapes]
    issues.extend(_duplicate_value_issues(shape_ids, label='hot-path representative shape'))
    for row in shapes:
        if not row.shape_id:
            issues.append('hot-path representative shape missing shape_id')
        if not row.shape or any(dimension <= 0 for dimension in row.shape):
            issues.append(f'{row.shape_id or "hot-path-shape.unresolved"} missing positive shape')
        if not row.dtype:
            issues.append(f'{row.shape_id or "hot-path-shape.unresolved"} missing dtype')
        if row.readers <= 0:
            issues.append(f'{row.shape_id or "hot-path-shape.unresolved"} missing readers')
        if row.reps_per_reader <= 0:
            issues.append(f'{row.shape_id or "hot-path-shape.unresolved"} missing reps_per_reader')
        if not row.source_ref:
            issues.append(f'{row.shape_id or "hot-path-shape.unresolved"} missing source_ref')
    return tuple(issues)


def _validate_hot_path_benchmarks(
    benchmarks: Sequence[HotPathBenchmarkObservation],
    *,
    shape_ids: set[str],
    carrier_ids: set[str],
) -> tuple[str, ...]:
    issues = []
    benchmark_ids = [row.benchmark_id for row in benchmarks]
    issues.extend(_duplicate_value_issues(benchmark_ids, label='hot-path benchmark observation'))
    for row in benchmarks:
        issues.extend(_validate_hot_path_benchmark(row, shape_ids, carrier_ids))
    return tuple(issues)


def _validate_hot_path_benchmark(
    row: HotPathBenchmarkObservation,
    shape_ids: set[str],
    carrier_ids: set[str],
) -> tuple[str, ...]:
    issues = []
    required_text = {
        'benchmark_id': row.benchmark_id,
        'shape_id': row.shape_id,
        'carrier_id': row.carrier_id,
        'access_pattern': row.access_pattern,
        'source_ref': row.source_ref,
        'interpretation': row.interpretation,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(
                f'{row.benchmark_id or "hot-path-benchmark.unresolved"} missing {field_name}'
            )
    if row.shape_id and row.shape_id not in shape_ids:
        issues.append(f'{row.benchmark_id} references unknown shape_id: {row.shape_id}')
    if row.carrier_id and row.carrier_id not in carrier_ids:
        issues.append(f'{row.benchmark_id} references unknown carrier_id: {row.carrier_id}')
    if row.logical_read_mb_per_wall_s <= 0:
        issues.append(f'{row.benchmark_id} missing positive logical_read_mb_per_wall_s')
    return tuple(issues)


def _validate_hot_path_carrier_decisions(
    decisions: Sequence[HotPathCarrierDecision],
    *,
    required_carrier_ids: Sequence[str],
) -> tuple[str, ...]:
    issues = []
    carrier_ids = [row.carrier_id for row in decisions]
    issues.extend(_duplicate_value_issues(carrier_ids, label='hot-path carrier decision'))
    missing = sorted(set(required_carrier_ids) - set(carrier_ids))
    if missing:
        issues.append(f'missing native hot-path carriers: {",".join(missing)}')
    for row in decisions:
        issues.extend(_validate_hot_path_carrier_decision(row))
    return tuple(issues)


def _validate_hot_path_carrier_decision(
    row: HotPathCarrierDecision,
) -> tuple[str, ...]:
    issues = []
    required_text = {
        'carrier_id': row.carrier_id,
        'carrier': row.carrier,
        'boundary': row.boundary,
        'selected_role': row.selected_role,
        'deletion_test': row.deletion_test,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.carrier_id or "hot-path-carrier.unresolved"} missing {field_name}')
    for field_name, value in {
        'strengths': row.strengths,
        'limitations': row.limitations,
        'required_publication_refs': row.required_publication_refs,
    }.items():
        if not value:
            issues.append(f'{row.carrier_id or "hot-path-carrier.unresolved"} missing {field_name}')
    if row.carrier_id == 'carrier.zarr-v3' and row.strict_memmap_replacement:
        issues.append('carrier.zarr-v3 must not be treated as a strict memmap replacement')
    return tuple(issues)


def _validate_unsupported_runtime_claims(
    proof_pack: NativeHotPathProofPack,
) -> tuple[str, ...]:
    issues = []
    if not proof_pack.unsupported_runtime_claims:
        issues.append(f'{proof_pack.proof_pack_id} missing unsupported_runtime_claims')
    for claim, value in proof_pack.unsupported_runtime_claims.items():
        if bool(value):
            issues.append(
                f'{proof_pack.proof_pack_id} unsupported runtime claim must remain false: {claim}'
            )
    return tuple(issues)


def _duplicate_value_issues(values: Iterable[str], *, label: str) -> list[str]:
    seen = set()
    duplicates = []
    for value in values:
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    return [f'duplicate {label}: {value}' for value in sorted(set(duplicates))]
