"""Data-platform mechanism role records.

Responsibility: validate data, query, lakehouse, ML, trading, and hot-path role declarations.
Usage: import from terminal architecture, data-platform policy, and proof-lane admission checks.
Boundary: role declaration validation only; no provider execution, data IO, or framework imports.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence

from attrs import field
from attrs import frozen

# ============================================================================
# Types and Constants
# ============================================================================

DATA_PLATFORM_ROLE_SCHEMA_VERSION = 'di-effect.data-platform-role.v1'

DATA_ROLE_STAGE_PROMOTED_SUPPORT = 'current-support'
DATA_ROLE_STAGE_TARGET_DESIGN = 'target-design'
DATA_ROLE_STAGE_POC_EVIDENCE = 'poc-evidence'
DATA_ROLE_STAGE_DEFERRED_CANDIDATE = 'deferred-candidate'
DATA_ROLE_STAGE_RESOLVER_LANE = 'resolver-lane'
DATA_ROLE_SUPPORT_STAGES = (
    DATA_ROLE_STAGE_PROMOTED_SUPPORT,
    DATA_ROLE_STAGE_TARGET_DESIGN,
    DATA_ROLE_STAGE_POC_EVIDENCE,
    DATA_ROLE_STAGE_DEFERRED_CANDIDATE,
    DATA_ROLE_STAGE_RESOLVER_LANE,
)

_FORBIDDEN_MECHANISM_ROLE_TOKENS = (
    'semantic-owner',
    'truth-owner',
    'source-of-truth',
)

# ============================================================================
# Public API
# ============================================================================


def normalize_data_role_text(value: object) -> str:
    """Return normalized data-platform role text."""
    return str(value or '').strip()


def normalize_data_role_tokens(value: object) -> tuple[str, ...]:
    """Return normalized data-platform role tokens."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token for token in (normalize_data_role_text(item) for item in raw_values) if token
    )


@frozen
class DataPlatformRoleRecord:
    """One data-platform mechanism role below repo-owned semantics."""

    role_id: str
    scenario: str
    semantic_authority_refs: str
    mechanism: str
    mechanism_role: str
    support_stage: str
    ir_refs: tuple[str, ...] = field(factory=tuple, converter=normalize_data_role_tokens)
    authority_refs: tuple[str, ...] = field(factory=tuple, converter=normalize_data_role_tokens)
    allowed_outputs: tuple[str, ...] = field(factory=tuple, converter=normalize_data_role_tokens)
    forbidden_ownership: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_data_role_tokens,
    )
    proof_gates: tuple[str, ...] = field(factory=tuple, converter=normalize_data_role_tokens)
    rejected_simplifications: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_data_role_tokens,
    )
    fallback_path: str = ''
    warm_alternate: str = ''
    cold_exit_substrate: str = ''
    agent_budget_note: str = ''
    performance_note: str = ''
    promotion_evidence_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_data_role_tokens,
    )

    def __attrs_post_init__(self) -> None:
        """Normalize data-platform role scalar fields."""
        for field_name in (
            'role_id',
            'scenario',
            'semantic_authority_refs',
            'mechanism',
            'mechanism_role',
            'support_stage',
            'fallback_path',
            'warm_alternate',
            'cold_exit_substrate',
            'agent_budget_note',
            'performance_note',
        ):
            object.__setattr__(
                self,
                field_name,
                normalize_data_role_text(getattr(self, field_name)),
            )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly data-platform role record."""
        return {
            'schema_version': DATA_PLATFORM_ROLE_SCHEMA_VERSION,
            'role_id': self.role_id,
            'scenario': self.scenario,
            'semantic_authority_refs': self.semantic_authority_refs,
            'mechanism': self.mechanism,
            'mechanism_role': self.mechanism_role,
            'support_stage': self.support_stage,
            'ir_refs': list(self.ir_refs),
            'authority_refs': list(self.authority_refs),
            'allowed_outputs': list(self.allowed_outputs),
            'forbidden_ownership': list(self.forbidden_ownership),
            'proof_gates': list(self.proof_gates),
            'rejected_simplifications': list(self.rejected_simplifications),
            'fallback_path': self.fallback_path,
            'warm_alternate': self.warm_alternate,
            'cold_exit_substrate': self.cold_exit_substrate,
            'agent_budget_note': self.agent_budget_note,
            'performance_note': self.performance_note,
            'promotion_evidence_refs': list(self.promotion_evidence_refs),
        }


def build_data_platform_role_record(  # noqa: PLR0913
    *,
    role_id: str,
    scenario: str,
    semantic_authority_refs: str,
    mechanism: str,
    mechanism_role: str,
    support_stage: str,
    ir_refs: object = None,
    authority_refs: object = None,
    allowed_outputs: object = None,
    forbidden_ownership: object = None,
    proof_gates: object = None,
    rejected_simplifications: object = None,
    fallback_path: str = '',
    warm_alternate: str = '',
    cold_exit_substrate: str = '',
    agent_budget_note: str = '',
    performance_note: str = '',
    promotion_evidence_refs: object = None,
) -> DataPlatformRoleRecord:
    """Build one normalized data-platform role record."""
    return DataPlatformRoleRecord(
        role_id=role_id,
        scenario=scenario,
        semantic_authority_refs=semantic_authority_refs,
        mechanism=mechanism,
        mechanism_role=mechanism_role,
        support_stage=support_stage,
        ir_refs=ir_refs or (),
        authority_refs=authority_refs or (),
        allowed_outputs=allowed_outputs or (),
        forbidden_ownership=forbidden_ownership or (),
        proof_gates=proof_gates or (),
        rejected_simplifications=rejected_simplifications or (),
        fallback_path=fallback_path,
        warm_alternate=warm_alternate,
        cold_exit_substrate=cold_exit_substrate,
        agent_budget_note=agent_budget_note,
        performance_note=performance_note,
        promotion_evidence_refs=promotion_evidence_refs or (),
    )


def validate_data_platform_role_records(
    records: Sequence[DataPlatformRoleRecord],
    *,
    required_role_ids: Sequence[str] = (),
    required_mechanisms: Sequence[str] = (),
    missing_label: str = 'data-platform roles',
) -> tuple[str, ...]:
    """Return validation issues for data-platform role records."""
    issues = []
    role_ids = [record.role_id for record in records]
    mechanisms = {_normalized_token(record.mechanism) for record in records}
    issues.extend(_duplicate_value_issues(role_ids, label='data-platform role'))
    missing_roles = sorted(set(required_role_ids) - set(role_ids))
    if missing_roles:
        issues.append(f'missing {missing_label}: {",".join(missing_roles)}')
    missing_mechanisms = sorted(
        {_normalized_token(item) for item in required_mechanisms} - mechanisms
    )
    if missing_mechanisms:
        issues.append(f'missing {missing_label} mechanisms: {",".join(missing_mechanisms)}')
    for record in records:
        issues.extend(validate_data_platform_role_record(record))
    return tuple(issues)


def validate_data_platform_role_record(record: DataPlatformRoleRecord) -> tuple[str, ...]:
    """Return validation issues for one data-platform role record."""
    issues = []
    required_text = {
        'role_id': record.role_id,
        'scenario': record.scenario,
        'semantic_authority_refs': record.semantic_authority_refs,
        'mechanism': record.mechanism,
        'mechanism_role': record.mechanism_role,
        'support_stage': record.support_stage,
        'fallback_path': record.fallback_path,
        'warm_alternate': record.warm_alternate,
        'cold_exit_substrate': record.cold_exit_substrate,
        'agent_budget_note': record.agent_budget_note,
        'performance_note': record.performance_note,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{record.role_id or "data-role.unresolved"} missing {field_name}')
    required_sequences = {
        'ir_refs': record.ir_refs,
        'authority_refs': record.authority_refs,
        'allowed_outputs': record.allowed_outputs,
        'forbidden_ownership': record.forbidden_ownership,
        'proof_gates': record.proof_gates,
        'rejected_simplifications': record.rejected_simplifications,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{record.role_id or "data-role.unresolved"} missing {field_name}')
    if record.support_stage and record.support_stage not in DATA_ROLE_SUPPORT_STAGES:
        issues.append(f'{record.role_id} uses unsupported support stage: {record.support_stage}')
    if (
        record.support_stage == DATA_ROLE_STAGE_PROMOTED_SUPPORT
        and not record.promotion_evidence_refs
    ):
        issues.append(f'{record.role_id} current support requires promotion evidence refs')
    issues.extend(_mechanism_role_issues(record))
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _mechanism_role_issues(record: DataPlatformRoleRecord) -> tuple[str, ...]:
    role_text = _normalized_token(record.mechanism_role)
    output_text = ' '.join(_normalized_token(item) for item in record.allowed_outputs)
    return tuple(
        f'{record.role_id} mechanism role must not claim {token}'
        for token in _FORBIDDEN_MECHANISM_ROLE_TOKENS
        if token in role_text or token in output_text
    )


def _duplicate_value_issues(values: Iterable[str], *, label: str) -> list[str]:
    seen = set()
    duplicates = []
    for value in values:
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    return [f'duplicate {label}: {value}' for value in sorted(set(duplicates))]


def _normalized_token(value: str) -> str:
    return normalize_data_role_text(value).lower().replace('_', '-').replace(' ', '-')
