"""Framework role membrane contracts.

Responsibility: define shared framework-admission membrane records and validation.
Usage: import from terminal architecture, proof-pack, and provider-boundary contract surfaces.
Boundary: value construction and validation only; no provider execution, registry IO, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_core.runtime.maps.backend import MapBackend
from di_effect_core.runtime.maps.backend import map_backend

# ============================================================================
# Types and Constants
# ============================================================================

FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION = 'di-effect.framework-role-membrane.v1'
SUPPORT_STATUS_CURRENT_LTS = 'current-lts'
SUPPORT_STATUS_TARGET_DESIGN = 'target-design'
SUPPORT_STATUS_DEFERRED_POST_LTS = 'deferred-post-lts'
FRAMEWORK_SUPPORT_STATUSES = (
    SUPPORT_STATUS_CURRENT_LTS,
    SUPPORT_STATUS_TARGET_DESIGN,
    SUPPORT_STATUS_DEFERRED_POST_LTS,
)
ROLE_KIND_PROVIDER = 'provider'
ROLE_KIND_EFFECT_HANDLER = 'effect_handler'
ROLE_KIND_COMPILER_TARGET = 'compiler_target'
ROLE_KIND_PROJECTION_SHELL = 'projection_shell'
ROLE_KIND_PROOF_TOOL = 'proof_tool'
ROLE_KIND_FRONT_END = 'front_end'
FRAMEWORK_ROLE_KINDS = (
    ROLE_KIND_PROVIDER,
    ROLE_KIND_EFFECT_HANDLER,
    ROLE_KIND_COMPILER_TARGET,
    ROLE_KIND_PROJECTION_SHELL,
    ROLE_KIND_PROOF_TOOL,
    ROLE_KIND_FRONT_END,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_framework_membrane_text(value: object) -> str:
    """Return normalized framework membrane text."""
    return str(value or '').strip()


def normalize_framework_membrane_tokens(value: object) -> tuple[str, ...]:
    """Return normalized framework membrane token refs."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token for token in (normalize_framework_membrane_text(item) for item in raw_values) if token
    )


@frozen
class FrameworkRoleMembrane:
    """One selected framework role membrane."""

    membrane_id: str
    domain: str
    owner_package: str
    owner_ref: str
    framework: str
    role: str
    role_kind: str
    support_status: str = SUPPORT_STATUS_TARGET_DESIGN
    canonical_inputs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_framework_membrane_tokens,
    )
    runtime_outputs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_framework_membrane_tokens,
    )
    proof_obligations: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_framework_membrane_tokens,
    )
    fallback_path: str = ''
    warm_alternate: str = ''
    cold_exit_substrate: str = ''
    forbidden_ownership: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_framework_membrane_tokens,
    )
    deletion_test: str = ''
    agent_budget_note: str = ''
    performance_note: str = ''
    promotion_evidence_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_framework_membrane_tokens,
    )
    metadata: 'MapBackend' = field(factory=map_backend, converter=map_backend)

    def __attrs_post_init__(self) -> None:
        """Normalize framework membrane scalar fields."""
        object.__setattr__(self, 'membrane_id', normalize_framework_membrane_text(self.membrane_id))
        object.__setattr__(self, 'domain', normalize_framework_membrane_text(self.domain))
        object.__setattr__(
            self,
            'owner_package',
            normalize_framework_membrane_text(self.owner_package),
        )
        object.__setattr__(self, 'owner_ref', normalize_framework_membrane_text(self.owner_ref))
        object.__setattr__(self, 'framework', normalize_framework_membrane_text(self.framework))
        object.__setattr__(self, 'role', normalize_framework_membrane_text(self.role))
        object.__setattr__(self, 'role_kind', normalize_framework_membrane_text(self.role_kind))
        object.__setattr__(
            self,
            'support_status',
            normalize_framework_membrane_text(self.support_status) or SUPPORT_STATUS_TARGET_DESIGN,
        )
        object.__setattr__(
            self,
            'fallback_path',
            normalize_framework_membrane_text(self.fallback_path),
        )
        object.__setattr__(
            self,
            'warm_alternate',
            normalize_framework_membrane_text(self.warm_alternate),
        )
        object.__setattr__(
            self,
            'cold_exit_substrate',
            normalize_framework_membrane_text(self.cold_exit_substrate),
        )
        object.__setattr__(
            self,
            'deletion_test',
            normalize_framework_membrane_text(self.deletion_test),
        )
        object.__setattr__(
            self,
            'agent_budget_note',
            normalize_framework_membrane_text(self.agent_budget_note),
        )
        object.__setattr__(
            self,
            'performance_note',
            normalize_framework_membrane_text(self.performance_note),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly role-membrane projection."""
        return {
            'schema_version': FRAMEWORK_ROLE_MEMBRANE_SCHEMA_VERSION,
            'membrane_id': self.membrane_id,
            'domain': self.domain,
            'owner_package': self.owner_package,
            'owner_ref': self.owner_ref,
            'framework': self.framework,
            'role': self.role,
            'role_kind': self.role_kind,
            'support_status': self.support_status,
            'canonical_inputs': list(self.canonical_inputs),
            'runtime_outputs': list(self.runtime_outputs),
            'proof_obligations': list(self.proof_obligations),
            'fallback_path': self.fallback_path,
            'warm_alternate': self.warm_alternate,
            'cold_exit_substrate': self.cold_exit_substrate,
            'forbidden_ownership': list(self.forbidden_ownership),
            'deletion_test': self.deletion_test,
            'agent_budget_note': self.agent_budget_note,
            'performance_note': self.performance_note,
            'promotion_evidence_refs': list(self.promotion_evidence_refs),
            'metadata': self.metadata.to_dict(),
        }


def build_framework_role_membrane(  # noqa: PLR0913
    *,
    membrane_id: str,
    domain: str,
    owner_package: str,
    owner_ref: str,
    framework: str,
    role: str,
    role_kind: str,
    support_status: str = SUPPORT_STATUS_TARGET_DESIGN,
    canonical_inputs: object = None,
    runtime_outputs: object = None,
    proof_obligations: object = None,
    fallback_path: str = '',
    warm_alternate: str = '',
    cold_exit_substrate: str = '',
    forbidden_ownership: object = None,
    deletion_test: str = '',
    agent_budget_note: str = '',
    performance_note: str = '',
    promotion_evidence_refs: object = None,
    metadata: Mapping[str, object] | None = None,
) -> FrameworkRoleMembrane:
    """Build one normalized framework role membrane."""
    return FrameworkRoleMembrane(
        membrane_id=membrane_id,
        domain=domain,
        owner_package=owner_package,
        owner_ref=owner_ref,
        framework=framework,
        role=role,
        role_kind=role_kind,
        support_status=support_status,
        canonical_inputs=canonical_inputs or (),
        runtime_outputs=runtime_outputs or (),
        proof_obligations=proof_obligations or (),
        fallback_path=fallback_path,
        warm_alternate=warm_alternate,
        cold_exit_substrate=cold_exit_substrate,
        forbidden_ownership=forbidden_ownership or (),
        deletion_test=deletion_test,
        agent_budget_note=agent_budget_note,
        performance_note=performance_note,
        promotion_evidence_refs=promotion_evidence_refs or (),
        metadata=metadata or {},
    )


def validate_framework_role_membranes(
    membranes: Sequence[FrameworkRoleMembrane],
    *,
    required_membrane_ids: Sequence[str] = (),
    missing_label: str = 'framework role membranes',
) -> tuple[str, ...]:
    """Return validation issues for framework role membrane records."""
    issues = []
    membrane_ids = [row.membrane_id for row in membranes]
    issues.extend(_duplicate_value_issues(membrane_ids, label='role membrane'))
    missing = sorted(set(required_membrane_ids) - set(membrane_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    for row in membranes:
        issues.extend(validate_framework_role_membrane(row))
    return tuple(issues)


def validate_framework_role_membrane(row: FrameworkRoleMembrane) -> tuple[str, ...]:
    """Return validation issues for one framework role membrane."""
    issues = []
    required_text = {
        'membrane_id': row.membrane_id,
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
            issues.append(f'{row.membrane_id or "membrane.unresolved"} missing {field_name}')
    required_sequences = {
        'canonical_inputs': row.canonical_inputs,
        'runtime_outputs': row.runtime_outputs,
        'proof_obligations': row.proof_obligations,
        'forbidden_ownership': row.forbidden_ownership,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.membrane_id or "membrane.unresolved"} missing {field_name}')
    if row.role_kind and row.role_kind not in FRAMEWORK_ROLE_KINDS:
        issues.append(f'{row.membrane_id} uses unsupported role kind: {row.role_kind}')
    if row.support_status not in FRAMEWORK_SUPPORT_STATUSES:
        issues.append(f'{row.membrane_id} uses unsupported support status: {row.support_status}')
    if row.support_status == SUPPORT_STATUS_CURRENT_LTS and not row.promotion_evidence_refs:
        issues.append(f'{row.membrane_id} current-lts support requires promotion evidence refs')
    if row.domain == 'global':
        issues.append(f'{row.membrane_id} must use a concrete owner domain rather than global')
    return tuple(issues)


# ============================================================================
# Private Helpers
# ============================================================================


def _duplicate_value_issues(values: Iterable[str], *, label: str) -> list[str]:
    seen = set()
    duplicates = []
    for value in values:
        if value in seen:
            duplicates.append(value)
        seen.add(value)
    return [f'duplicate {label}: {value}' for value in sorted(set(duplicates))]
