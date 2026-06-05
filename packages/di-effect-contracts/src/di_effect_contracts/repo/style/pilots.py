"""Implementation style pilot contracts.

Responsibility: define shared records for first-subject DI-Effect style migration pilots.
Usage: import from terminal architecture, migration gates, and future style proof surfaces.
Boundary: value construction and validation only; no migration, provider execution, or source scan.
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
from di_effect_contracts.repo.style.audits import normalize_implementation_style_text
from di_effect_contracts.repo.style.audits import normalize_implementation_style_tokens

# ============================================================================
# Types and Constants
# ============================================================================

IMPLEMENTATION_STYLE_PILOT_SCHEMA_VERSION = 'di-effect.implementation-style-pilot.v1'
STYLE_PILOT_SUPPORT_CLAIM = 'target-pilot-only'
STYLE_PILOT_STATUS_TARGET_RECORDED = 'target-recorded'
STYLE_PILOT_STATUSES = (STYLE_PILOT_STATUS_TARGET_RECORDED,)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ImplementationStylePilot:
    """One first-subject DI-Effect implementation style pilot row."""

    pilot_id: str
    rail: str
    subject_ref: str
    owner_package: str
    owner_ref: str
    declaration_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    artifact_envelope_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    typed_ir_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    effect_program_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    injected_handler_env_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    result_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    evidence_bundle_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    chronicle_fact_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    pure_core_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    provider_handler_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    generated_projection_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    forbidden_coupling: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    deletion_test: str = ''
    migration_status: str = STYLE_PILOT_STATUS_TARGET_RECORDED
    support_claim: str = STYLE_PILOT_SUPPORT_CLAIM

    def __attrs_post_init__(self) -> None:
        """Normalize implementation-style pilot scalar fields."""
        object.__setattr__(self, 'pilot_id', normalize_implementation_style_text(self.pilot_id))
        object.__setattr__(self, 'rail', normalize_ir_family_rail(self.rail))
        object.__setattr__(
            self,
            'subject_ref',
            normalize_implementation_style_text(self.subject_ref),
        )
        object.__setattr__(
            self,
            'owner_package',
            normalize_implementation_style_text(self.owner_package),
        )
        object.__setattr__(self, 'owner_ref', normalize_implementation_style_text(self.owner_ref))
        object.__setattr__(
            self,
            'deletion_test',
            normalize_implementation_style_text(self.deletion_test),
        )
        object.__setattr__(
            self,
            'migration_status',
            normalize_implementation_style_text(self.migration_status).lower(),
        )
        object.__setattr__(
            self,
            'support_claim',
            normalize_implementation_style_text(self.support_claim).lower(),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly implementation-style pilot projection."""
        return {
            'schema_version': IMPLEMENTATION_STYLE_PILOT_SCHEMA_VERSION,
            'pilot_id': self.pilot_id,
            'rail': self.rail,
            'subject_ref': self.subject_ref,
            'owner_package': self.owner_package,
            'owner_ref': self.owner_ref,
            'declaration_refs': list(self.declaration_refs),
            'artifact_envelope_refs': list(self.artifact_envelope_refs),
            'typed_ir_refs': list(self.typed_ir_refs),
            'effect_program_refs': list(self.effect_program_refs),
            'injected_handler_env_refs': list(self.injected_handler_env_refs),
            'result_refs': list(self.result_refs),
            'evidence_bundle_refs': list(self.evidence_bundle_refs),
            'chronicle_fact_refs': list(self.chronicle_fact_refs),
            'pure_core_refs': list(self.pure_core_refs),
            'provider_handler_refs': list(self.provider_handler_refs),
            'generated_projection_refs': list(self.generated_projection_refs),
            'forbidden_coupling': list(self.forbidden_coupling),
            'deletion_test': self.deletion_test,
            'migration_status': self.migration_status,
            'support_claim': self.support_claim,
        }


def build_implementation_style_pilot(  # noqa: PLR0913
    *,
    pilot_id: str,
    rail: str,
    subject_ref: str,
    owner_package: str,
    owner_ref: str,
    declaration_refs: object = None,
    artifact_envelope_refs: object = None,
    typed_ir_refs: object = None,
    effect_program_refs: object = None,
    injected_handler_env_refs: object = None,
    result_refs: object = None,
    evidence_bundle_refs: object = None,
    chronicle_fact_refs: object = None,
    pure_core_refs: object = None,
    provider_handler_refs: object = None,
    generated_projection_refs: object = None,
    forbidden_coupling: object = None,
    deletion_test: str = '',
    migration_status: str = STYLE_PILOT_STATUS_TARGET_RECORDED,
    support_claim: str = STYLE_PILOT_SUPPORT_CLAIM,
) -> ImplementationStylePilot:
    """Build one normalized implementation-style pilot row."""
    return ImplementationStylePilot(
        pilot_id=pilot_id,
        rail=rail,
        subject_ref=subject_ref,
        owner_package=owner_package,
        owner_ref=owner_ref,
        declaration_refs=declaration_refs or (),
        artifact_envelope_refs=artifact_envelope_refs or (),
        typed_ir_refs=typed_ir_refs or (),
        effect_program_refs=effect_program_refs or (),
        injected_handler_env_refs=injected_handler_env_refs or (),
        result_refs=result_refs or (),
        evidence_bundle_refs=evidence_bundle_refs or (),
        chronicle_fact_refs=chronicle_fact_refs or (),
        pure_core_refs=pure_core_refs or (),
        provider_handler_refs=provider_handler_refs or (),
        generated_projection_refs=generated_projection_refs or (),
        forbidden_coupling=forbidden_coupling or (),
        deletion_test=deletion_test,
        migration_status=migration_status,
        support_claim=support_claim,
    )


def validate_implementation_style_pilots(
    pilots: Sequence[ImplementationStylePilot],
    *,
    required_pilot_ids: Sequence[str] = (),
    required_rails: Sequence[str] = (),
    missing_label: str = 'implementation style pilots',
) -> tuple[str, ...]:
    """Return validation issues for implementation-style pilot rows."""
    issues = []
    pilot_ids = [row.pilot_id for row in pilots]
    issues.extend(_duplicate_value_issues(pilot_ids, label='implementation style pilot'))
    missing = sorted(set(required_pilot_ids) - set(pilot_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    rails = {row.rail for row in pilots}
    for rail in required_rails:
        normalized_rail = normalize_ir_family_rail(rail)
        if normalized_rail not in rails:
            issues.append(f'{missing_label} must include the {normalized_rail} rail')
    for row in pilots:
        issues.extend(validate_implementation_style_pilot(row))
    return tuple(issues)


def validate_implementation_style_pilot(row: ImplementationStylePilot) -> tuple[str, ...]:
    """Return validation issues for one implementation-style pilot row."""
    issues = []
    required_text = {
        'pilot_id': row.pilot_id,
        'rail': row.rail,
        'subject_ref': row.subject_ref,
        'owner_package': row.owner_package,
        'owner_ref': row.owner_ref,
        'deletion_test': row.deletion_test,
        'migration_status': row.migration_status,
        'support_claim': row.support_claim,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.pilot_id or "style-pilot.unresolved"} missing {field_name}')
    required_sequences = {
        'declaration_refs': row.declaration_refs,
        'artifact_envelope_refs': row.artifact_envelope_refs,
        'typed_ir_refs': row.typed_ir_refs,
        'effect_program_refs': row.effect_program_refs,
        'injected_handler_env_refs': row.injected_handler_env_refs,
        'result_refs': row.result_refs,
        'evidence_bundle_refs': row.evidence_bundle_refs,
        'chronicle_fact_refs': row.chronicle_fact_refs,
        'pure_core_refs': row.pure_core_refs,
        'provider_handler_refs': row.provider_handler_refs,
        'generated_projection_refs': row.generated_projection_refs,
        'forbidden_coupling': row.forbidden_coupling,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.pilot_id or "style-pilot.unresolved"} missing {field_name}')
    if row.rail and row.rail not in IR_FAMILY_RAILS:
        issues.append(f'{row.pilot_id} uses unsupported rail: {row.rail}')
    if row.migration_status and row.migration_status not in STYLE_PILOT_STATUSES:
        issues.append(f'{row.pilot_id} uses unsupported migration status: {row.migration_status}')
    if row.support_claim != STYLE_PILOT_SUPPORT_CLAIM:
        issues.append(f'{row.pilot_id} support claim must be {STYLE_PILOT_SUPPORT_CLAIM}')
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
