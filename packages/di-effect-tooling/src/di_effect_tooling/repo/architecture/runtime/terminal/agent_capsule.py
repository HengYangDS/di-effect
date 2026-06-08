"""Terminal architecture agent capsule projection.

Responsibility: project the terminal architecture contract into bounded agent-facing context.
Usage: import from architecture CLI, policy checks, and future workcell/capsule surfaces.
Boundary: read-only projection and validation only; terminal semantics stay in the contract rows.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from typing import cast

from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TERMINAL_ARCHITECTURE_CONTRACT_ID,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TERMINAL_IMPLEMENTATION_FLOW,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import TERMINAL_PUBLIC_FLOW
from di_effect_tooling.repo.architecture.runtime.terminal_contract import TERMINAL_SUPPORT_CLAIM
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    TerminalArchitectureContract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    terminal_architecture_contract,
)
from di_effect_tooling.repo.architecture.runtime.terminal_contract import (
    validate_terminal_architecture_contract,
)

# ============================================================================
# Types and Constants
# ============================================================================

TERMINAL_AGENT_CAPSULE_SCHEMA_VERSION = 'di-effect.terminal-agent-capsule.v1'
TERMINAL_AGENT_CAPSULE_ID = 'terminal-agent-capsule.di-effect-kernel-compiler'
TERMINAL_AGENT_CAPSULE_SUPPORT_CLAIM = 'target-agent-capsule-only'
_CAPSULE_LIST_KEYS = (
    'subject_cards',
    'ir_families',
    'role_membranes',
    'style_pilots',
    'data_platform_roles',
    'hot_path_proof_packs',
)

# ============================================================================
# Public API
# ============================================================================


def build_terminal_agent_capsule(
    contract: TerminalArchitectureContract | None = None,
) -> dict[str, object]:
    """Return a compact agent-facing projection of the terminal architecture contract."""
    source = contract or terminal_architecture_contract()
    return {
        'schema_version': TERMINAL_AGENT_CAPSULE_SCHEMA_VERSION,
        'capsule_id': TERMINAL_AGENT_CAPSULE_ID,
        'contract_id': source.contract_id,
        'support_claim': TERMINAL_AGENT_CAPSULE_SUPPORT_CLAIM,
        'contract_support_claim': source.support_claim,
        'public_flow': list(source.public_flow),
        'implementation_flow': list(source.implementation_flow),
        'agent_rules': [
            'consume bounded refs and owner surfaces before opening broad repository context',
            'treat framework rows as role membranes rather than current backend activation',
            'preserve repo-owned IR, evidence, and Chronicle authority across both rails',
        ],
        'counts': {
            'subject_cards': len(source.subject_cards),
            'ir_families': len(source.ir_families),
            'role_membranes': len(source.role_membranes),
            'style_pilots': len(source.style_pilots),
            'data_platform_roles': len(source.data_platform_roles),
            'hot_path_proof_packs': len(source.hot_path_proof_packs),
        },
        'subject_cards': [_subject_card_capsule(row.to_dict()) for row in source.subject_cards],
        'ir_families': [_ir_family_capsule(row.to_dict()) for row in source.ir_families],
        'role_membranes': [_role_membrane_capsule(row.to_dict()) for row in source.role_membranes],
        'style_pilots': [_style_pilot_capsule(row.to_dict()) for row in source.style_pilots],
        'data_platform_roles': [
            _data_platform_role_capsule(row.to_dict()) for row in source.data_platform_roles
        ],
        'hot_path_proof_packs': [
            _hot_path_proof_pack_capsule(row.to_dict()) for row in source.hot_path_proof_packs
        ],
    }


def validate_terminal_agent_capsule(
    payload: Mapping[str, object],
    *,
    contract: TerminalArchitectureContract | None = None,
) -> tuple[str, ...]:
    """Return validation issues for one terminal agent capsule payload."""
    issues = []
    source = contract or terminal_architecture_contract()
    issues.extend(validate_terminal_architecture_contract(source))
    issues.extend(_validate_capsule_scalars(payload))
    issues.extend(_validate_capsule_flows(payload))
    issues.extend(_validate_capsule_counts(payload))
    issues.extend(_validate_agent_rules(payload))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_capsule_scalars(payload: Mapping[str, object]) -> tuple[str, ...]:
    issues = []
    required_scalars = {
        'schema_version': TERMINAL_AGENT_CAPSULE_SCHEMA_VERSION,
        'capsule_id': TERMINAL_AGENT_CAPSULE_ID,
        'contract_id': TERMINAL_ARCHITECTURE_CONTRACT_ID,
        'support_claim': TERMINAL_AGENT_CAPSULE_SUPPORT_CLAIM,
        'contract_support_claim': TERMINAL_SUPPORT_CLAIM,
    }
    for field_name, expected in required_scalars.items():
        value = payload.get(field_name)
        if value != expected:
            issues.append(f'terminal agent capsule {field_name} must be {expected!r}')
    return tuple(issues)


def _validate_capsule_flows(payload: Mapping[str, object]) -> tuple[str, ...]:
    issues = []
    if tuple(cast('Sequence[object]', payload.get('public_flow') or ())) != TERMINAL_PUBLIC_FLOW:
        issues.append('terminal agent capsule public_flow must match terminal public flow')
    if (
        tuple(cast('Sequence[object]', payload.get('implementation_flow') or ()))
        != TERMINAL_IMPLEMENTATION_FLOW
    ):
        issues.append(
            'terminal agent capsule implementation_flow must match terminal implementation flow'
        )
    return tuple(issues)


def _validate_capsule_counts(payload: Mapping[str, object]) -> tuple[str, ...]:
    issues = []
    counts_value = payload.get('counts')
    counts: Mapping[str, object]
    if isinstance(counts_value, Mapping):
        counts = cast('Mapping[str, object]', counts_value)
    else:
        issues.append('terminal agent capsule missing counts')
        counts = {}
    for key in _CAPSULE_LIST_KEYS:
        rows = payload.get(key)
        if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
            issues.append(f'terminal agent capsule {key} must be a list')
            continue
        expected_count = counts.get(key)
        if expected_count != len(rows):
            issues.append(
                f'terminal agent capsule {key} count mismatch: '
                f'counts={expected_count!r} rows={len(rows)}'
            )
    return tuple(issues)


def _validate_agent_rules(payload: Mapping[str, object]) -> tuple[str, ...]:
    agent_rules = payload.get('agent_rules')
    if not isinstance(agent_rules, Sequence) or isinstance(agent_rules, (str, bytes)):
        return ('terminal agent capsule agent_rules must be a non-empty list',)
    if not agent_rules:
        return ('terminal agent capsule agent_rules must be non-empty',)
    return ()


def _subject_card_capsule(row: Mapping[str, object]) -> dict[str, object]:
    return _select(
        row,
        (
            'subject_id',
            'subject_kind',
            'rail',
            'owner_package',
            'owner_surface',
            'contract_refs',
            'allowed_root_refs',
            'ir_family_refs',
            'proof_command_refs',
            'forbidden_context_refs',
            'token_budget_note',
        ),
    )


def _ir_family_capsule(row: Mapping[str, object]) -> dict[str, object]:
    return _select(
        row,
        (
            'family_id',
            'rail',
            'owns',
            'allowed_backends',
            'forbidden_ownership',
        ),
    )


def _role_membrane_capsule(row: Mapping[str, object]) -> dict[str, object]:
    return _select(
        row,
        (
            'membrane_id',
            'domain',
            'owner_package',
            'framework',
            'role_kind',
            'support_status',
            'canonical_inputs',
            'runtime_outputs',
            'proof_obligations',
            'forbidden_ownership',
            'deletion_test',
            'agent_budget_note',
            'performance_note',
        ),
    )


def _style_pilot_capsule(row: Mapping[str, object]) -> dict[str, object]:
    return _select(
        row,
        (
            'pilot_id',
            'rail',
            'subject_ref',
            'owner_package',
            'owner_ref',
            'typed_ir_refs',
            'effect_program_refs',
            'injected_handler_env_refs',
            'result_refs',
            'evidence_bundle_refs',
            'chronicle_fact_refs',
            'forbidden_coupling',
            'deletion_test',
        ),
    )


def _data_platform_role_capsule(row: Mapping[str, object]) -> dict[str, object]:
    return _select(
        row,
        (
            'role_id',
            'scenario',
            'semantic_authority_refs',
            'mechanism',
            'mechanism_role',
            'support_stage',
            'ir_refs',
            'allowed_outputs',
            'forbidden_ownership',
            'proof_gates',
            'rejected_simplifications',
            'fallback_path',
            'warm_alternate',
            'cold_exit_substrate',
            'agent_budget_note',
            'performance_note',
        ),
    )


def _hot_path_proof_pack_capsule(row: Mapping[str, object]) -> dict[str, object]:
    carrier_rows = cast('Sequence[Mapping[str, object]]', row.get('carrier_decisions') or ())
    benchmark_rows = cast('Sequence[Mapping[str, object]]', row.get('benchmark_observations') or ())
    publication_contract = cast('Mapping[str, object]', row.get('publication_contract') or {})
    consumer_rows = cast(
        'Sequence[Mapping[str, object]]',
        publication_contract.get('consumer_observations') or (),
    )
    candidate_rows = cast(
        'Sequence[Mapping[str, object]]',
        publication_contract.get('carrier_candidate_evaluations') or (),
    )
    return {
        **_select(
            row,
            (
                'proof_pack_id',
                'subject_ref',
                'support_claim',
                'alpha_consumer_count',
                'poc_refs',
                'unsupported_runtime_claims',
                'conclusions',
            ),
        ),
        'carrier_decisions': [
            _select(
                carrier,
                (
                    'carrier_id',
                    'carrier',
                    'boundary',
                    'same_host_memory_mapping',
                    'mutable',
                    'inline_metadata',
                    'strict_memmap_replacement',
                    'required_publication_refs',
                    'deletion_test',
                ),
            )
            for carrier in carrier_rows
        ],
        'benchmark_observation_ids': [
            str(benchmark.get('benchmark_id') or '') for benchmark in benchmark_rows
        ],
        'consumer_observation_ids': [
            str(observation.get('observation_id') or '') for observation in consumer_rows
        ],
        'carrier_candidate_evaluation_ids': [
            str(candidate.get('evaluation_id') or '') for candidate in candidate_rows
        ],
        'selected_first_hot_carrier_ids': [
            str(candidate.get('carrier_id') or '')
            for candidate in candidate_rows
            if bool(candidate.get('selected_first_hot_carrier'))
        ],
    }


def _select(row: Mapping[str, object], keys: Sequence[str]) -> dict[str, object]:
    return {key: row[key] for key in keys if key in row}
