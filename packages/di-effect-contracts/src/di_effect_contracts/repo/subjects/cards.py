"""Agent-facing subject-card contracts.

Responsibility: define bounded subject cards for owner, contract, and proof-context lookup.
Usage: import from terminal architecture, capsules, semantic graph, and proof-selection surfaces.
Boundary: value construction and validation only; no repository scanning, proof execution, or IO.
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

SUBJECT_CARD_SCHEMA_VERSION = 'di-effect.subject-card.v1'
SUBJECT_CARD_SUPPORT_CLAIM = 'target-subject-card-only'
SUBJECT_CARD_KIND_PACKAGE = 'package'
SUBJECT_CARD_KIND_DOCS = 'docs'
SUBJECT_CARD_KIND_DATASET = 'dataset'
SUBJECT_CARD_KIND_FEATURE = 'feature'
SUBJECT_CARD_KIND_MODEL = 'model'
SUBJECT_CARD_KIND_BACKTEST = 'backtest'
SUBJECT_CARD_KIND_SERVICE = 'service'
SUBJECT_CARD_KIND_HOT_PROJECTION = 'hot_projection'
SUBJECT_CARD_KINDS = (
    SUBJECT_CARD_KIND_PACKAGE,
    SUBJECT_CARD_KIND_DOCS,
    SUBJECT_CARD_KIND_DATASET,
    SUBJECT_CARD_KIND_FEATURE,
    SUBJECT_CARD_KIND_MODEL,
    SUBJECT_CARD_KIND_BACKTEST,
    SUBJECT_CARD_KIND_SERVICE,
    SUBJECT_CARD_KIND_HOT_PROJECTION,
)

# ============================================================================
# Public API
# ============================================================================


def normalize_subject_card_text(value: object) -> str:
    """Return normalized subject-card text."""
    return str(value or '').strip()


def normalize_subject_card_tokens(value: object) -> tuple[str, ...]:
    """Return normalized subject-card token refs."""
    if value in (None, ''):
        return ()
    if isinstance(value, str):
        raw_values: Iterable[object] = (value,)
    elif isinstance(value, Iterable):
        raw_values = value
    else:
        raw_values = (value,)
    return tuple(
        token for token in (normalize_subject_card_text(item) for item in raw_values) if token
    )


@frozen
class SubjectCard:
    """One bounded agent-facing subject card."""

    subject_id: str
    subject_kind: str
    rail: str
    owner_package: str
    owner_surface: str
    contract_refs: tuple[str, ...] = field(factory=tuple, converter=normalize_subject_card_tokens)
    allowed_root_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    ir_family_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    artifact_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    proof_closure_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    proof_command_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    evidence_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    chronicle_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    forbidden_context_refs: tuple[str, ...] = field(
        factory=tuple,
        converter=normalize_subject_card_tokens,
    )
    token_budget_note: str = ''
    support_claim: str = SUBJECT_CARD_SUPPORT_CLAIM

    def __attrs_post_init__(self) -> None:
        """Normalize subject-card scalar fields."""
        object.__setattr__(self, 'subject_id', normalize_subject_card_text(self.subject_id))
        object.__setattr__(
            self,
            'subject_kind',
            normalize_subject_card_text(self.subject_kind).lower(),
        )
        object.__setattr__(self, 'rail', normalize_ir_family_rail(self.rail))
        object.__setattr__(
            self,
            'owner_package',
            normalize_subject_card_text(self.owner_package),
        )
        object.__setattr__(
            self,
            'owner_surface',
            normalize_subject_card_text(self.owner_surface),
        )
        object.__setattr__(
            self,
            'token_budget_note',
            normalize_subject_card_text(self.token_budget_note),
        )
        object.__setattr__(
            self,
            'support_claim',
            normalize_subject_card_text(self.support_claim).lower(),
        )

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-friendly subject-card projection."""
        return {
            'schema_version': SUBJECT_CARD_SCHEMA_VERSION,
            'subject_id': self.subject_id,
            'subject_kind': self.subject_kind,
            'rail': self.rail,
            'owner_package': self.owner_package,
            'owner_surface': self.owner_surface,
            'contract_refs': list(self.contract_refs),
            'allowed_root_refs': list(self.allowed_root_refs),
            'ir_family_refs': list(self.ir_family_refs),
            'artifact_refs': list(self.artifact_refs),
            'proof_closure_refs': list(self.proof_closure_refs),
            'proof_command_refs': list(self.proof_command_refs),
            'evidence_refs': list(self.evidence_refs),
            'chronicle_refs': list(self.chronicle_refs),
            'forbidden_context_refs': list(self.forbidden_context_refs),
            'token_budget_note': self.token_budget_note,
            'support_claim': self.support_claim,
        }


def build_subject_card(  # noqa: PLR0913
    *,
    subject_id: str,
    subject_kind: str,
    rail: str,
    owner_package: str,
    owner_surface: str,
    contract_refs: object = None,
    allowed_root_refs: object = None,
    ir_family_refs: object = None,
    artifact_refs: object = None,
    proof_closure_refs: object = None,
    proof_command_refs: object = None,
    evidence_refs: object = None,
    chronicle_refs: object = None,
    forbidden_context_refs: object = None,
    token_budget_note: str = '',
    support_claim: str = SUBJECT_CARD_SUPPORT_CLAIM,
) -> SubjectCard:
    """Build one normalized subject-card record."""
    return SubjectCard(
        subject_id=subject_id,
        subject_kind=subject_kind,
        rail=rail,
        owner_package=owner_package,
        owner_surface=owner_surface,
        contract_refs=contract_refs or (),
        allowed_root_refs=allowed_root_refs or (),
        ir_family_refs=ir_family_refs or (),
        artifact_refs=artifact_refs or (),
        proof_closure_refs=proof_closure_refs or (),
        proof_command_refs=proof_command_refs or (),
        evidence_refs=evidence_refs or (),
        chronicle_refs=chronicle_refs or (),
        forbidden_context_refs=forbidden_context_refs or (),
        token_budget_note=token_budget_note,
        support_claim=support_claim,
    )


def validate_subject_cards(
    cards: Sequence[SubjectCard],
    *,
    required_subject_ids: Sequence[str] = (),
    required_subject_kinds: Sequence[str] = (),
    missing_label: str = 'subject cards',
) -> tuple[str, ...]:
    """Return validation issues for subject-card records."""
    issues = []
    subject_ids = [row.subject_id for row in cards]
    issues.extend(_duplicate_value_issues(subject_ids, label='subject card'))
    missing = sorted(set(required_subject_ids) - set(subject_ids))
    if missing:
        issues.append(f'missing {missing_label}: {",".join(missing)}')
    subject_kinds = {row.subject_kind for row in cards}
    for subject_kind in required_subject_kinds:
        normalized_kind = normalize_subject_card_text(subject_kind).lower()
        if normalized_kind not in subject_kinds:
            issues.append(f'{missing_label} must include the {normalized_kind} kind')
    for row in cards:
        issues.extend(validate_subject_card(row))
    return tuple(issues)


def validate_subject_card(row: SubjectCard) -> tuple[str, ...]:
    """Return validation issues for one subject-card record."""
    issues = []
    required_text = {
        'subject_id': row.subject_id,
        'subject_kind': row.subject_kind,
        'rail': row.rail,
        'owner_package': row.owner_package,
        'owner_surface': row.owner_surface,
        'token_budget_note': row.token_budget_note,
        'support_claim': row.support_claim,
    }
    for field_name, value in required_text.items():
        if not value:
            issues.append(f'{row.subject_id or "subject-card.unresolved"} missing {field_name}')
    required_sequences = {
        'contract_refs': row.contract_refs,
        'allowed_root_refs': row.allowed_root_refs,
        'ir_family_refs': row.ir_family_refs,
        'artifact_refs': row.artifact_refs,
        'proof_closure_refs': row.proof_closure_refs,
        'proof_command_refs': row.proof_command_refs,
        'evidence_refs': row.evidence_refs,
        'chronicle_refs': row.chronicle_refs,
        'forbidden_context_refs': row.forbidden_context_refs,
    }
    for field_name, value in required_sequences.items():
        if not value:
            issues.append(f'{row.subject_id or "subject-card.unresolved"} missing {field_name}')
    if row.rail and row.rail not in IR_FAMILY_RAILS:
        issues.append(f'{row.subject_id} uses unsupported rail: {row.rail}')
    if row.subject_kind and row.subject_kind not in SUBJECT_CARD_KINDS:
        issues.append(f'{row.subject_id} uses unsupported subject kind: {row.subject_kind}')
    if row.support_claim != SUBJECT_CARD_SUPPORT_CLAIM:
        issues.append(f'{row.subject_id} support claim must be {SUBJECT_CARD_SUPPORT_CLAIM}')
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
