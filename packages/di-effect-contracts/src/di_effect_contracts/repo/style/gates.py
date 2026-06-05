"""Implementation style gate contracts.

Responsibility: define shared policy-gate records for DI-Effect implementation style boundaries.
Usage: import from terminal architecture, proof gates, and migration planning surfaces.
Boundary: value construction and validation only; no source scanning, migration, or execution.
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
from di_effect_contracts.repo.style.audits import STYLE_SURFACE_KINDS
from di_effect_contracts.repo.style.audits import normalize_implementation_style_text
from di_effect_contracts.repo.style.audits import normalize_implementation_style_tokens

# ============================================================================
# Types and Constants
# ============================================================================

IMPLEMENTATION_STYLE_GATE_SCHEMA_VERSION = 'di-effect.implementation-style-gate.v1'
STYLE_GATE_SUPPORT_CLAIM = 'target-policy-gate-only'
STYLE_GATE_MODE_POLICY = 'policy'
STYLE_GATE_MODE_LINT = 'lint'
STYLE_GATE_MODES = (STYLE_GATE_MODE_POLICY, STYLE_GATE_MODE_LINT)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ImplementationStyleGate:
    """One DI-Effect implementation style policy gate row."""

    gate_id: str
    rail: str
    surface_kind: str
    gate_mode: str
    owner_package: str
    owner_ref: str
    example_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    allowed_edge_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    forbidden_pattern_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    enforcement_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    proof_tool_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    negative_fixture_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    deletion_test: str = ''
    support_claim: str = STYLE_GATE_SUPPORT_CLAIM

    def __attrs_post_init__(self) -> None:
        """Normalize implementation-style gate scalar fields."""
        object.__setattr__(self, 'gate_id', normalize_implementation_style_text(self.gate_id))
        object.__setattr__(self, 'rail', normalize_ir_family_rail(self.rail))
        object.__setattr__(
            self,
            'surface_kind',
            normalize_implementation_style_text(self.surface_kind).lower(),
        )
        object.__setattr__(
            self,
            'gate_mode',
            normalize_implementation_style_text(self.gate_mode).lower(),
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
            'support_claim',
            normalize_implementation_style_text(self.support_claim).lower(),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly implementation-style gate projection."""
        return {
            'schema_version': IMPLEMENTATION_STYLE_GATE_SCHEMA_VERSION,
            'gate_id': self.gate_id,
            'rail': self.rail,
            'surface_kind': self.surface_kind,
            'gate_mode': self.gate_mode,
            'owner_package': self.owner_package,
            'owner_ref': self.owner_ref,
            'example_refs': list(self.example_refs),
            'allowed_edge_refs': list(self.allowed_edge_refs),
            'forbidden_pattern_refs': list(self.forbidden_pattern_refs),
            'enforcement_refs': list(self.enforcement_refs),
            'proof_tool_refs': list(self.proof_tool_refs),
            'negative_fixture_refs': list(self.negative_fixture_refs),
            'deletion_test': self.deletion_test,
            'support_claim': self.support_claim,
        }


def build_implementation_style_gate(  # noqa: PLR0913
    *,
    gate_id: str,
    rail: str,
    surface_kind: str,
    gate_mode: str,
    owner_package: str,
    owner_ref: str,
    example_refs: object = None,
    allowed_edge_refs: object = None,
    forbidden_pattern_refs: object = None,
    enforcement_refs: object = None,
    proof_tool_refs: object = None,
    negative_fixture_refs: object = None,
    deletion_test: str = '',
    support_claim: str = STYLE_GATE_SUPPORT_CLAIM,
) -> ImplementationStyleGate:
    """Build one normalized implementation-style gate row."""
    return ImplementationStyleGate(
        gate_id=gate_id,
        rail=rail,
        surface_kind=surface_kind,
        gate_mode=gate_mode,
        owner_package=owner_package,
        owner_ref=owner_ref,
        example_refs=example_refs or (),
        allowed_edge_refs=allowed_edge_refs or (),
        forbidden_pattern_refs=forbidden_pattern_refs or (),
        enforcement_refs=enforcement_refs or (),
        proof_tool_refs=proof_tool_refs or (),
        negative_fixture_refs=negative_fixture_refs or (),
        deletion_test=deletion_test,
        support_claim=support_claim,
    )


def validate_implementation_style_gates(
    gates: Sequence[ImplementationStyleGate],
    *,
    required_gate_ids: Sequence[str] = (),
    required_surface_kinds: Sequence[str] = (),
    missing_label: str = 'implementation style gates',
) -> tuple[str, ...]:
    """Return validation issues for implementation-style gate rows."""
    issues = []
    gate_ids = [row.gate_id for row in gates]
    issues.extend(_duplicate_value_issues(gate_ids, label='implementation style gate'))
    missing = sorted(set(required_gate_ids) - set(gate_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    surface_kinds = {row.surface_kind for row in gates}
    for surface_kind in required_surface_kinds:
        normalized_surface = normalize_implementation_style_text(surface_kind).lower()
        if normalized_surface not in surface_kinds:
            issues.append(f'{missing_label} must include the {normalized_surface} surface')
    for row in gates:
        issues.extend(validate_implementation_style_gate(row))
    return tuple(issues)


def validate_implementation_style_gate(row: ImplementationStyleGate) -> tuple[str, ...]:
    """Return validation issues for one implementation-style gate row."""
    issues = []
    required_text = {
        'gate_id': row.gate_id,
        'rail': row.rail,
        'surface_kind': row.surface_kind,
        'gate_mode': row.gate_mode,
        'owner_package': row.owner_package,
        'owner_ref': row.owner_ref,
        'deletion_test': row.deletion_test,
        'support_claim': row.support_claim,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.gate_id or "style-gate.unresolved"} missing {field_name}')
    required_sequences = {
        'example_refs': row.example_refs,
        'allowed_edge_refs': row.allowed_edge_refs,
        'forbidden_pattern_refs': row.forbidden_pattern_refs,
        'enforcement_refs': row.enforcement_refs,
        'proof_tool_refs': row.proof_tool_refs,
        'negative_fixture_refs': row.negative_fixture_refs,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.gate_id or "style-gate.unresolved"} missing {field_name}')
    if row.rail and row.rail not in IR_FAMILY_RAILS:
        issues.append(f'{row.gate_id} uses unsupported rail: {row.rail}')
    if row.surface_kind and row.surface_kind not in STYLE_SURFACE_KINDS:
        issues.append(f'{row.gate_id} uses unsupported surface kind: {row.surface_kind}')
    if row.gate_mode and row.gate_mode not in STYLE_GATE_MODES:
        issues.append(f'{row.gate_id} uses unsupported gate mode: {row.gate_mode}')
    if row.support_claim != STYLE_GATE_SUPPORT_CLAIM:
        issues.append(f'{row.gate_id} support claim must be {STYLE_GATE_SUPPORT_CLAIM}')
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
