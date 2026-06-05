"""Implementation style audit contracts.

Responsibility: define shared records for DI-Effect implementation style migration audits.
Usage: import from terminal architecture and future style-gate proof surfaces.
Boundary: value construction and validation only; no source scanning, mutation, or migration.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Sequence

from attrs import field
from attrs import frozen

from di_effect_contracts.repo.ir.families import IR_FAMILY_RAILS
from di_effect_contracts.repo.ir.families import normalize_ir_family_rail

# ============================================================================
# Types and Constants
# ============================================================================

IMPLEMENTATION_STYLE_AUDIT_SCHEMA_VERSION = 'di-effect.implementation-style-audit.v1'
STYLE_SURFACE_CLI = 'cli'
STYLE_SURFACE_RUNNER = 'runner'
STYLE_SURFACE_SERVICE = 'service'
STYLE_SURFACE_POLICY = 'policy'
STYLE_SURFACE_ADAPTER = 'adapter'
STYLE_SURFACE_DATA_PIPELINE = 'data_pipeline'
STYLE_SURFACE_KINDS = (
    STYLE_SURFACE_CLI,
    STYLE_SURFACE_RUNNER,
    STYLE_SURFACE_SERVICE,
    STYLE_SURFACE_POLICY,
    STYLE_SURFACE_ADAPTER,
    STYLE_SURFACE_DATA_PIPELINE,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_implementation_style_text(value: object) -> str:
    """Return normalized implementation-style text."""
    return str(value or '').strip()


def normalize_implementation_style_tokens(value: object) -> tuple[str, ...]:
    """Return normalized implementation-style token refs."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token
        for token in (normalize_implementation_style_text(item) for item in raw_values)
        if token
    )


@frozen
class ImplementationStyleAudit:
    """One DI-Effect implementation style audit row."""

    audit_id: str
    rail: str
    surface_kind: str
    owner_package: str
    owner_ref: str
    current_risk: str
    terminal_rewrite: str
    pure_core_candidates: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    effect_program_candidates: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    provider_handler_candidates: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    generated_projection_candidates: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    local_mechanism_deletion_candidates: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    proof_closure: str = ''
    forbidden_coupling: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )

    def __attrs_post_init__(self) -> None:
        """Normalize implementation-style scalar fields."""
        object.__setattr__(self, 'audit_id', normalize_implementation_style_text(self.audit_id))
        object.__setattr__(self, 'rail', normalize_ir_family_rail(self.rail))
        object.__setattr__(
            self,
            'surface_kind',
            normalize_implementation_style_text(self.surface_kind).lower(),
        )
        object.__setattr__(
            self,
            'owner_package',
            normalize_implementation_style_text(self.owner_package),
        )
        object.__setattr__(self, 'owner_ref', normalize_implementation_style_text(self.owner_ref))
        object.__setattr__(
            self,
            'current_risk',
            normalize_implementation_style_text(self.current_risk),
        )
        object.__setattr__(
            self,
            'terminal_rewrite',
            normalize_implementation_style_text(self.terminal_rewrite),
        )
        object.__setattr__(
            self,
            'proof_closure',
            normalize_implementation_style_text(self.proof_closure),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly implementation-style audit projection."""
        return {
            'schema_version': IMPLEMENTATION_STYLE_AUDIT_SCHEMA_VERSION,
            'audit_id': self.audit_id,
            'rail': self.rail,
            'surface_kind': self.surface_kind,
            'owner_package': self.owner_package,
            'owner_ref': self.owner_ref,
            'current_risk': self.current_risk,
            'terminal_rewrite': self.terminal_rewrite,
            'pure_core_candidates': list(self.pure_core_candidates),
            'effect_program_candidates': list(self.effect_program_candidates),
            'provider_handler_candidates': list(self.provider_handler_candidates),
            'generated_projection_candidates': list(self.generated_projection_candidates),
            'local_mechanism_deletion_candidates': list(self.local_mechanism_deletion_candidates),
            'proof_closure': self.proof_closure,
            'forbidden_coupling': list(self.forbidden_coupling),
        }


def build_implementation_style_audit(  # noqa: PLR0913
    *,
    audit_id: str,
    rail: str,
    surface_kind: str,
    owner_package: str,
    owner_ref: str,
    current_risk: str,
    terminal_rewrite: str,
    pure_core_candidates: object = None,
    effect_program_candidates: object = None,
    provider_handler_candidates: object = None,
    generated_projection_candidates: object = None,
    local_mechanism_deletion_candidates: object = None,
    proof_closure: str = '',
    forbidden_coupling: object = None,
) -> ImplementationStyleAudit:
    """Build one normalized implementation-style audit row."""
    return ImplementationStyleAudit(
        audit_id=audit_id,
        rail=rail,
        surface_kind=surface_kind,
        owner_package=owner_package,
        owner_ref=owner_ref,
        current_risk=current_risk,
        terminal_rewrite=terminal_rewrite,
        pure_core_candidates=pure_core_candidates or (),
        effect_program_candidates=effect_program_candidates or (),
        provider_handler_candidates=provider_handler_candidates or (),
        generated_projection_candidates=generated_projection_candidates or (),
        local_mechanism_deletion_candidates=local_mechanism_deletion_candidates or (),
        proof_closure=proof_closure,
        forbidden_coupling=forbidden_coupling or (),
    )


def validate_implementation_style_audits(
    audits: Sequence[ImplementationStyleAudit],
    *,
    required_audit_ids: Sequence[str] = (),
    required_surface_kinds: Sequence[str] = (),
    missing_label: str = 'implementation style audits',
) -> tuple[str, ...]:
    """Return validation issues for implementation-style audit rows."""
    issues = []
    audit_ids = [row.audit_id for row in audits]
    issues.extend(_duplicate_value_issues(audit_ids, label='implementation style audit'))
    missing = sorted(set(required_audit_ids) - set(audit_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    surface_kinds = {row.surface_kind for row in audits}
    for surface_kind in required_surface_kinds:
        normalized_surface = normalize_implementation_style_text(surface_kind).lower()
        if normalized_surface not in surface_kinds:
            issues.append(f'{missing_label} must include the {normalized_surface} surface')
    for row in audits:
        issues.extend(validate_implementation_style_audit(row))
    return tuple(issues)


def validate_implementation_style_audit(row: ImplementationStyleAudit) -> tuple[str, ...]:
    """Return validation issues for one implementation-style audit row."""
    issues = []
    required_text = {
        'audit_id': row.audit_id,
        'rail': row.rail,
        'surface_kind': row.surface_kind,
        'owner_package': row.owner_package,
        'owner_ref': row.owner_ref,
        'current_risk': row.current_risk,
        'terminal_rewrite': row.terminal_rewrite,
        'proof_closure': row.proof_closure,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.audit_id or "style-audit.unresolved"} missing {field_name}')
    required_sequences = {
        'pure_core_candidates': row.pure_core_candidates,
        'effect_program_candidates': row.effect_program_candidates,
        'provider_handler_candidates': row.provider_handler_candidates,
        'generated_projection_candidates': row.generated_projection_candidates,
        'local_mechanism_deletion_candidates': row.local_mechanism_deletion_candidates,
        'forbidden_coupling': row.forbidden_coupling,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.audit_id or "style-audit.unresolved"} missing {field_name}')
    if row.rail and row.rail not in IR_FAMILY_RAILS:
        issues.append(f'{row.audit_id} uses unsupported rail: {row.rail}')
    if row.surface_kind and row.surface_kind not in STYLE_SURFACE_KINDS:
        issues.append(f'{row.audit_id} uses unsupported surface kind: {row.surface_kind}')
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
