"""IR-family contract records.

Responsibility: define shared IR-family taxonomy records and validation.
Usage: import from terminal architecture, proof-pack, and provider-boundary contract surfaces.
Boundary: value construction and validation only; no IR registry, lowering, or provider execution.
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

IR_FAMILY_SCHEMA_VERSION = 'di-effect.ir-family.v1'
IR_RAIL_SYSTEM = 'system'
IR_RAIL_SHARED = 'shared'
IR_RAIL_CAPABILITY = 'capability'
IR_FAMILY_RAILS = (
    IR_RAIL_SYSTEM,
    IR_RAIL_SHARED,
    IR_RAIL_CAPABILITY,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_ir_family_text(value: object) -> str:
    """Return normalized IR-family text."""
    return str(value or '').strip()


def normalize_ir_family_rail(value: object) -> str:
    """Return normalized IR-family rail text."""
    return normalize_ir_family_text(value).lower()


def normalize_ir_family_tokens(value: object) -> tuple[str, ...]:
    """Return normalized IR-family token refs."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token for token in (normalize_ir_family_text(item) for item in raw_values) if token
    )


@frozen
class IRFamily:
    """One shared IR-family taxonomy record."""

    family_id: str
    rail: str
    owns: str
    allowed_backends: tuple[str, ...] = field(factory=tuple, converter=normalize_ir_family_tokens)
    forbidden_ownership: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_ir_family_tokens,
    )

    def __attrs_post_init__(self) -> None:
        """Normalize IR-family scalar fields."""
        object.__setattr__(self, 'family_id', normalize_ir_family_text(self.family_id))
        object.__setattr__(self, 'rail', normalize_ir_family_rail(self.rail))
        object.__setattr__(self, 'owns', normalize_ir_family_text(self.owns))

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly IR-family projection."""
        return {
            'schema_version': IR_FAMILY_SCHEMA_VERSION,
            'family_id': self.family_id,
            'rail': self.rail,
            'owns': self.owns,
            'allowed_backends': list(self.allowed_backends),
            'forbidden_ownership': list(self.forbidden_ownership),
        }


def build_ir_family(
    *,
    family_id: str,
    rail: str,
    owns: str,
    allowed_backends: object = None,
    forbidden_ownership: object = None,
) -> IRFamily:
    """Build one normalized IR-family record."""
    return IRFamily(
        family_id=family_id,
        rail=rail,
        owns=owns,
        allowed_backends=allowed_backends or (),
        forbidden_ownership=forbidden_ownership or (),
    )


def validate_ir_families(
    families: Sequence[IRFamily],
    *,
    required_family_ids: Sequence[str] = (),
    required_rails: Sequence[str] = (),
    missing_label: str = 'IR families',
) -> tuple[str, ...]:
    """Return validation issues for IR-family records."""
    issues = []
    family_ids = [row.family_id for row in families]
    issues.extend(_duplicate_value_issues(family_ids, label='IR family'))
    missing = sorted(set(required_family_ids) - set(family_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    rails = {row.rail for row in families}
    for rail in required_rails:
        normalized_rail = normalize_ir_family_rail(rail)
        if normalized_rail not in rails:
            issues.append(f'{missing_label} must include the {normalized_rail} rail')
    for row in families:
        issues.extend(validate_ir_family(row))
    return tuple(issues)


def validate_ir_family(row: IRFamily) -> tuple[str, ...]:
    """Return validation issues for one IR-family record."""
    issues = []
    required_text = {
        'family_id': row.family_id,
        'rail': row.rail,
        'owns': row.owns,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.family_id or "ir-family.unresolved"} missing {field_name}')
    if row.rail and row.rail not in IR_FAMILY_RAILS:
        issues.append(f'{row.family_id} uses unsupported rail: {row.rail}')
    if not row.allowed_backends:
        issues.append(f'{row.family_id or "ir-family.unresolved"} missing allowed_backends')
    if not row.forbidden_ownership:
        issues.append(f'{row.family_id or "ir-family.unresolved"} missing forbidden_ownership')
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
