"""Proposal capability metadata parsing."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import (
    CAPABILITY_BULLET_RE,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import (
    CAPABILITY_SECTION_RE,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import CHANGE_RE
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import (
    FACET_METADATA_RE,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import (
    PRIMARY_INVARIANT_RE,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import REASON_RE
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import REUSE_RE
from di_effect_tooling.repo.openspec_change.model.proposal_contract.patterns import SUBJECT_RE

# ============================================================================
# Public API
# ============================================================================


def parse_proposal_capability_sections(
    text: str,
) -> Tuple[Dict[str, Tuple[ProposalCapabilityEntry, ...]], Tuple[str, ...], Tuple[str, ...]]:
    """Parse proposal capability sections into structured entries."""
    sections: Dict[str, Tuple[ProposalCapabilityEntry, ...]] = {}
    seen_titles: List[str] = []
    errors: List[str] = []

    for match in CAPABILITY_SECTION_RE.finditer(text):
        title = match.group('title').strip()
        seen_titles.append(title)
        body = match.group('body')
        stripped = body.strip()
        if not stripped or stripped.lower().startswith('none'):
            sections[title] = ()
            continue
        entries: List[ProposalCapabilityEntry] = []
        for bullet_text in _capability_bullet_blocks(body):
            bullet = CAPABILITY_BULLET_RE.match(bullet_text)
            if bullet is None:
                errors.append(f'{title}: invalid capability bullet: {bullet_text}')
                continue
            capability = bullet.group('quoted') or bullet.group('plain') or ''
            metadata = str(bullet.group('meta') or '').strip()
            entries.append(
                ProposalCapabilityEntry(
                    section=title,
                    capability=capability,
                    metadata=metadata,
                    primary_invariant=_optional_match_value(PRIMARY_INVARIANT_RE, metadata),
                    change=_optional_match_value(CHANGE_RE, metadata),
                    reason=_optional_match_value(REASON_RE, metadata),
                    subject=_optional_match_value(SUBJECT_RE, metadata),
                    reuse=_optional_match_value(REUSE_RE, metadata),
                    dynamic_facets=parse_dynamic_facet_metadata(metadata),
                )
            )
        sections[title] = tuple(entries)
    return sections, tuple(seen_titles), tuple(errors)


def parse_dynamic_facet_metadata(metadata: str) -> Dict[str, Tuple[str, ...]]:
    """Parse optional proposal dynamic facet metadata from one bullet."""
    mapping: Dict[str, List[str]] = {}
    for match in FACET_METADATA_RE.finditer(str(metadata or '')):
        axis = str(match.group('axis') or '').strip().lower()
        if not axis:
            continue
        values = _split_facet_values(match.group('values'))
        if not values:
            continue
        bucket = mapping.setdefault(axis, [])
        for value in values:
            if value not in bucket:
                bucket.append(value)
    return {axis: tuple(values) for axis, values in mapping.items()}


# ============================================================================
# Private Helpers
# ============================================================================


def _capability_bullet_blocks(body: str) -> Tuple[str, ...]:
    bullets: List[str] = []
    current: Optional[str] = None
    for raw_line in body.splitlines():
        stripped = raw_line.strip()
        if not stripped:
            continue
        if stripped.startswith('- '):
            if current is not None:
                bullets.append(current)
            current = stripped
            continue
        if current is None or not raw_line[:1].isspace():
            continue
        current = f'{current} {stripped}'
    if current is not None:
        bullets.append(current)
    return tuple(bullets)


def _optional_match_value(pattern: Pattern[str], text: str) -> Optional[str]:
    match = pattern.search(text)
    if match is None:
        return None
    value = str(match.group('value') or '').strip()
    return value or None


def _split_facet_values(raw: str) -> Tuple[str, ...]:
    ordered: List[str] = []
    seen: Set[str] = set()
    for token in str(raw or '').split(','):
        value = token.strip().lower()
        if value and value not in seen:
            ordered.append(value)
            seen.add(value)
    return tuple(ordered)
