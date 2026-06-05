"""Implementation style example contracts.

Responsibility: define shared records for DI-Effect implementation style guide examples.
Usage: import from terminal architecture, style gates, and migration planning proof surfaces.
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

IMPLEMENTATION_STYLE_EXAMPLE_SCHEMA_VERSION = 'di-effect.implementation-style-example.v1'
STYLE_EXAMPLE_SUPPORT_CLAIM = 'style-guide-example-only'
DI_EFFECT_IMPLEMENTATION_FLOW = (
    'Declaration',
    'ArtifactEnvelope',
    'TypedIR',
    'EffectProgram',
    'InjectedHandlerEnv',
    'Result',
    'EvidenceBundle',
    'ChronicleFact',
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class ImplementationStyleExample:
    """One DI-Effect implementation style guide example row."""

    example_id: str
    rail: str
    surface_kind: str
    owner_package: str
    owner_ref: str
    declaration_ref: str
    artifact_envelope_ref: str
    typed_ir_ref: str
    effect_program_ref: str
    injected_handler_env_ref: str
    result_ref: str
    evidence_bundle_ref: str
    chronicle_fact_ref: str
    allowed_edge_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    forbidden_patterns: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    proof_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_implementation_style_tokens,
    )
    deletion_test: str = ''
    support_claim: str = STYLE_EXAMPLE_SUPPORT_CLAIM
    implementation_flow: tuple[str, ...] = field(
        default=DI_EFFECT_IMPLEMENTATION_FLOW,
        converter=normalize_implementation_style_tokens,
    )

    def __attrs_post_init__(self) -> None:
        """Normalize implementation-style example scalar fields."""
        object.__setattr__(self, 'example_id', normalize_implementation_style_text(self.example_id))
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
        for field_name in (
            'declaration_ref',
            'artifact_envelope_ref',
            'typed_ir_ref',
            'effect_program_ref',
            'injected_handler_env_ref',
            'result_ref',
            'evidence_bundle_ref',
            'chronicle_fact_ref',
            'deletion_test',
        ):
            object.__setattr__(
                self,
                field_name,
                normalize_implementation_style_text(getattr(self, field_name)),
            )
        object.__setattr__(
            self,
            'support_claim',
            normalize_implementation_style_text(self.support_claim).lower(),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly implementation-style example projection."""
        return {
            'schema_version': IMPLEMENTATION_STYLE_EXAMPLE_SCHEMA_VERSION,
            'example_id': self.example_id,
            'rail': self.rail,
            'surface_kind': self.surface_kind,
            'owner_package': self.owner_package,
            'owner_ref': self.owner_ref,
            'implementation_flow': list(self.implementation_flow),
            'declaration_ref': self.declaration_ref,
            'artifact_envelope_ref': self.artifact_envelope_ref,
            'typed_ir_ref': self.typed_ir_ref,
            'effect_program_ref': self.effect_program_ref,
            'injected_handler_env_ref': self.injected_handler_env_ref,
            'result_ref': self.result_ref,
            'evidence_bundle_ref': self.evidence_bundle_ref,
            'chronicle_fact_ref': self.chronicle_fact_ref,
            'allowed_edge_refs': list(self.allowed_edge_refs),
            'forbidden_patterns': list(self.forbidden_patterns),
            'proof_refs': list(self.proof_refs),
            'deletion_test': self.deletion_test,
            'support_claim': self.support_claim,
        }


def build_implementation_style_example(  # noqa: PLR0913
    *,
    example_id: str,
    rail: str,
    surface_kind: str,
    owner_package: str,
    owner_ref: str,
    declaration_ref: str,
    artifact_envelope_ref: str,
    typed_ir_ref: str,
    effect_program_ref: str,
    injected_handler_env_ref: str,
    result_ref: str,
    evidence_bundle_ref: str,
    chronicle_fact_ref: str,
    allowed_edge_refs: object = None,
    forbidden_patterns: object = None,
    proof_refs: object = None,
    deletion_test: str = '',
    support_claim: str = STYLE_EXAMPLE_SUPPORT_CLAIM,
    implementation_flow: object = DI_EFFECT_IMPLEMENTATION_FLOW,
) -> ImplementationStyleExample:
    """Build one normalized implementation-style example row."""
    return ImplementationStyleExample(
        example_id=example_id,
        rail=rail,
        surface_kind=surface_kind,
        owner_package=owner_package,
        owner_ref=owner_ref,
        declaration_ref=declaration_ref,
        artifact_envelope_ref=artifact_envelope_ref,
        typed_ir_ref=typed_ir_ref,
        effect_program_ref=effect_program_ref,
        injected_handler_env_ref=injected_handler_env_ref,
        result_ref=result_ref,
        evidence_bundle_ref=evidence_bundle_ref,
        chronicle_fact_ref=chronicle_fact_ref,
        allowed_edge_refs=allowed_edge_refs or (),
        forbidden_patterns=forbidden_patterns or (),
        proof_refs=proof_refs or (),
        deletion_test=deletion_test,
        support_claim=support_claim,
        implementation_flow=implementation_flow,
    )


def validate_implementation_style_examples(
    examples: Sequence[ImplementationStyleExample],
    *,
    required_example_ids: Sequence[str] = (),
    required_surface_kinds: Sequence[str] = (),
    required_rails: Sequence[str] = (),
    missing_label: str = 'implementation style examples',
) -> tuple[str, ...]:
    """Return validation issues for implementation-style example rows."""
    issues = []
    example_ids = [row.example_id for row in examples]
    issues.extend(_duplicate_value_issues(example_ids, label='implementation style example'))
    missing = sorted(set(required_example_ids) - set(example_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    rails = {row.rail for row in examples}
    for rail in required_rails:
        normalized_rail = normalize_ir_family_rail(rail)
        if normalized_rail not in rails:
            issues.append(f'{missing_label} must include the {normalized_rail} rail')
    surface_kinds = {row.surface_kind for row in examples}
    for surface_kind in required_surface_kinds:
        normalized_surface = normalize_implementation_style_text(surface_kind).lower()
        if normalized_surface not in surface_kinds:
            issues.append(f'{missing_label} must include the {normalized_surface} surface')
    for row in examples:
        issues.extend(validate_implementation_style_example(row))
    return tuple(issues)


def validate_implementation_style_example(row: ImplementationStyleExample) -> tuple[str, ...]:
    """Return validation issues for one implementation-style example row."""
    issues = []
    required_text = {
        'example_id': row.example_id,
        'rail': row.rail,
        'surface_kind': row.surface_kind,
        'owner_package': row.owner_package,
        'owner_ref': row.owner_ref,
        'declaration_ref': row.declaration_ref,
        'artifact_envelope_ref': row.artifact_envelope_ref,
        'typed_ir_ref': row.typed_ir_ref,
        'effect_program_ref': row.effect_program_ref,
        'injected_handler_env_ref': row.injected_handler_env_ref,
        'result_ref': row.result_ref,
        'evidence_bundle_ref': row.evidence_bundle_ref,
        'chronicle_fact_ref': row.chronicle_fact_ref,
        'deletion_test': row.deletion_test,
        'support_claim': row.support_claim,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.example_id or "style-example.unresolved"} missing {field_name}')
    required_sequences = {
        'implementation_flow': row.implementation_flow,
        'allowed_edge_refs': row.allowed_edge_refs,
        'forbidden_patterns': row.forbidden_patterns,
        'proof_refs': row.proof_refs,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.example_id or "style-example.unresolved"} missing {field_name}')
    if row.implementation_flow and row.implementation_flow != DI_EFFECT_IMPLEMENTATION_FLOW:
        issues.append(f'{row.example_id} must preserve the DI-Effect implementation flow')
    if row.rail and row.rail not in IR_FAMILY_RAILS:
        issues.append(f'{row.example_id} uses unsupported rail: {row.rail}')
    if row.surface_kind and row.surface_kind not in STYLE_SURFACE_KINDS:
        issues.append(f'{row.example_id} uses unsupported surface kind: {row.surface_kind}')
    if row.support_claim != STYLE_EXAMPLE_SUPPORT_CLAIM:
        issues.append(f'{row.example_id} support claim must be {STYLE_EXAMPLE_SUPPORT_CLAIM}')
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
