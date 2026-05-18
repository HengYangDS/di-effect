"""Governance runtime adapter invocation.

Responsibility: invoke optional observe/advise governance runtime adapters and merge their refs.
Usage: import from ``GovernanceTransitionRuntime`` after the planning outcome exists.
Boundary: adapter invocation and outcome reconstruction only; no built-in scanners, advice
producers, proof runners, Chronicle writers, projection publishers, mutation, or rollback behavior.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Callable
from typing import Mapping
from typing import Optional
from typing import Tuple
from typing import cast

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_contracts.repo.governance.kernel.errors import GovernanceError
from di_effect_contracts.repo.governance.kernel.errors import build_governance_error
from di_effect_contracts.repo.transitions.runtime.evidence import build_evidence_bundle
from di_effect_contracts.repo.transitions.runtime.normalization import (
    normalize_transition_runtime_tokens,
)
from di_effect_contracts.repo.transitions.runtime.outcomes import TransitionOutcome
from di_effect_contracts.repo.transitions.runtime.outcomes import build_transition_outcome
from di_effect_contracts.repo.transitions.runtime.runs import build_transition_run
from di_effect_core.result.base import Result
from di_effect_core.result.predicates import is_result_instance

# ============================================================================
# Types and Constants
# ============================================================================

_ADAPTER_EXCEPTION_CODE = 'governance.runtime_adapter_exception'
_ADAPTER_FAILURE_CODE = 'governance.runtime_adapter_failure'

# ============================================================================
# Public API
# ============================================================================


@frozen
class GovernanceRuntimeAdapters:
    """Optional observe/advise governance runtime adapter set."""

    state_scanner: object = None
    advice_producer: object = None
    proof_runner: object = None
    evidence_publisher: object = None
    chronicle_publisher: object = None
    projection_publisher: object = None


@frozen
class GovernanceRuntimeAdapterResult:
    """Normalized refs emitted by optional runtime adapters."""

    scanner_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    advice_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    proof_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    evidence_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    chronicle_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )
    projection_refs: Tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_transition_runtime_tokens,
    )


def run_governance_runtime_adapters(
    outcome: TransitionOutcome,
    adapters: GovernanceRuntimeAdapters,
) -> Result[GovernanceError, GovernanceRuntimeAdapterResult]:
    """Invoke optional runtime adapters and return normalized refs."""
    scanner = _invoke_adapter(
        adapters.state_scanner,
        ('scan_state', 'scan'),
        outcome.run.plan,
        stage='scan',
    )
    if scanner.is_failure():
        return _adapter_result_failure(scanner)
    advice = _invoke_adapter(
        adapters.advice_producer,
        ('produce_advice', 'advise'),
        outcome.run.plan,
        outcome.evidence_bundle,
        stage='advise',
    )
    if advice.is_failure():
        return _adapter_result_failure(advice)
    proof = _invoke_adapter(
        adapters.proof_runner,
        ('run_proofs', 'run'),
        outcome.run.plan,
        outcome.evidence_bundle,
        stage='prove',
    )
    if proof.is_failure():
        return _adapter_result_failure(proof)
    evidence = _invoke_adapter(
        adapters.evidence_publisher,
        ('publish_evidence', 'publish'),
        outcome.evidence_bundle,
        stage='evidence',
    )
    if evidence.is_failure():
        return _adapter_result_failure(evidence)
    chronicle = _invoke_adapter(
        adapters.chronicle_publisher,
        ('publish_chronicle', 'publish'),
        outcome.chronicle_event.to_dict(),
        stage='chronicle',
    )
    if chronicle.is_failure():
        return _adapter_result_failure(chronicle)
    projection = _invoke_adapter(
        adapters.projection_publisher,
        ('publish_projection', 'publish'),
        outcome,
        stage='projection',
    )
    if projection.is_failure():
        return _adapter_result_failure(projection)
    return Result.success(
        GovernanceRuntimeAdapterResult(
            scanner_refs=_refs_from_result(scanner.unwrap()),
            advice_refs=_refs_from_result(advice.unwrap()),
            proof_refs=_refs_from_result(proof.unwrap()),
            evidence_refs=_refs_from_result(evidence.unwrap()),
            chronicle_refs=_refs_from_result(chronicle.unwrap()),
            projection_refs=_refs_from_result(projection.unwrap()),
        )
    )


def apply_governance_runtime_adapter_result(
    outcome: TransitionOutcome,
    adapter_result: GovernanceRuntimeAdapterResult,
) -> TransitionOutcome:
    """Return an outcome updated with adapter refs and execution metadata."""
    evidence = outcome.evidence_bundle
    if evidence is None:
        return outcome
    merged_evidence_refs = _merge_tokens(
        evidence.evidence_refs,
        adapter_result.scanner_refs,
        adapter_result.advice_refs,
        adapter_result.proof_refs,
        adapter_result.evidence_refs,
        adapter_result.chronicle_refs,
        adapter_result.projection_refs,
    )
    updated_evidence = build_evidence_bundle(
        bundle_id=evidence.bundle_id,
        transition_id=evidence.transition_id,
        status=evidence.status,
        proof_set_ids=evidence.proof_set_ids,
        artifact_refs=evidence.artifact_refs,
        evidence_refs=merged_evidence_refs,
        replay_commands=evidence.replay_commands,
        summary=evidence.summary,
        metadata=evidence.metadata.to_dict(),
    )
    run_metadata = outcome.run.metadata.to_dict()
    run_metadata.update(
        {
            'scanner.executed': bool(adapter_result.scanner_refs),
            'advice.executed': bool(adapter_result.advice_refs),
            'proof.executed': bool(adapter_result.proof_refs),
            'evidence_publisher.executed': bool(adapter_result.evidence_refs),
            'chronicle_publisher.executed': bool(adapter_result.chronicle_refs),
            'projection_publisher.executed': bool(adapter_result.projection_refs),
        }
    )
    updated_run = build_transition_run(
        run_id=outcome.run.run_id,
        plan=outcome.run.plan,
        status=outcome.run.status,
        backend_refs=_merge_tokens(outcome.run.backend_refs, _adapter_backend_refs(adapter_result)),
        evidence_bundle=updated_evidence,
        started_at=outcome.run.started_at,
        finished_at=outcome.run.finished_at,
        metadata=run_metadata,
    )
    outcome_metadata = outcome.metadata.to_dict()
    outcome_metadata.update(
        {
            'scanner.refs': adapter_result.scanner_refs,
            'advice.refs': adapter_result.advice_refs,
            'proof.refs': adapter_result.proof_refs,
            'evidence.refs': adapter_result.evidence_refs,
            'chronicle.refs': adapter_result.chronicle_refs,
            'projection.refs': adapter_result.projection_refs,
        }
    )
    return build_transition_outcome(
        run=updated_run,
        status=outcome.status,
        evidence_bundle=updated_evidence,
        chronicle_event=outcome.chronicle_event.to_dict(),
        notes=outcome.notes,
        metadata=outcome_metadata,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _invoke_adapter(
    adapter: object,
    method_names: Tuple[str, ...],
    *args: object,
    stage: str,
) -> Result[GovernanceError, object]:
    if adapter is None:
        return Result.success(())
    method = _resolve_adapter_method(adapter, method_names)
    if method is None:
        return Result.failure(
            build_governance_error(
                _ADAPTER_FAILURE_CODE,
                'missing governance runtime adapter method',
                stage=stage,
                details={'methods': method_names},
            )
        )
    try:
        value = method(*args)
    except Exception as exc:  # noqa: BLE001
        return Result.failure(
            build_governance_error(
                _ADAPTER_EXCEPTION_CODE,
                str(exc),
                stage=stage,
                details={'exception_type': type(exc).__name__},
            )
        )
    if is_result_instance(value):
        result_value = cast(Result[object, object], value)
        return result_value.fold(
            lambda error: Result.failure(_coerce_governance_error(error, stage=stage)),
            Result.success,
        )
    return Result.success(value)


def _adapter_result_failure(
    result: Result[GovernanceError, object],
) -> Result[GovernanceError, GovernanceRuntimeAdapterResult]:
    return result.fold(
        Result.failure,
        lambda _value: Result.failure(
            build_governance_error(
                _ADAPTER_FAILURE_CODE,
                'unexpected successful governance runtime adapter result',
                stage='adapter',
            )
        ),
    )


def _resolve_adapter_method(
    adapter: object,
    method_names: Tuple[str, ...],
) -> Optional[Callable[..., object]]:
    for method_name in method_names:
        method = getattr(adapter, method_name, None)
        if callable(method):
            return method
    if callable(adapter):
        return adapter
    return None


def _refs_from_result(value: object) -> Tuple[str, ...]:
    if isinstance(value, Mapping):
        mapping_value = cast(Mapping[object, object], value)
        return normalize_transition_runtime_tokens(
            mapping_value.get('refs') or mapping_value.get('ref')
        )
    return normalize_transition_runtime_tokens(value)


def _merge_tokens(*rows: object) -> Tuple[str, ...]:
    values = []
    seen = set()
    for row in rows:
        for token in normalize_transition_runtime_tokens(row):
            if token in seen:
                continue
            seen.add(token)
            values.append(token)
    return tuple(values)


def _adapter_backend_refs(adapter_result: GovernanceRuntimeAdapterResult) -> Tuple[str, ...]:
    refs = []
    if adapter_result.scanner_refs:
        refs.append('governance.adapter.scanner')
    if adapter_result.advice_refs:
        refs.append('governance.adapter.advice')
    if adapter_result.proof_refs:
        refs.append('governance.adapter.proof')
    if adapter_result.evidence_refs:
        refs.append('governance.adapter.evidence')
    if adapter_result.chronicle_refs:
        refs.append('governance.adapter.chronicle')
    if adapter_result.projection_refs:
        refs.append('governance.adapter.projection')
    return tuple(refs)


def _coerce_governance_error(error: object, *, stage: str) -> GovernanceError:
    if isinstance(error, GovernanceError):
        return error
    if isinstance(error, Exception):
        return build_governance_error(
            _ADAPTER_EXCEPTION_CODE,
            str(error),
            stage=stage,
            details={'exception_type': type(error).__name__},
        )
    return build_governance_error(
        _ADAPTER_FAILURE_CODE,
        str(error or 'governance runtime adapter failed'),
        stage=stage,
    )
