"""Shared OpenSpec proposal capability contract helpers.

Responsibility: Read, parse, and validate proposal capability sections against the live contract.
Usage: Import from OpenSpec routing, validation, and other proposal-aware repo tooling.
Boundary: Local proposal file reads plus local policy loads only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Pattern
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_dynamic_facets import load_dynamic_facet_axes
from di_effect_tooling.repo.openspec_dynamic_facets import parse_dynamic_facet_metadata
from di_effect_tooling.repo.openspec_dynamic_facets import validate_dynamic_facet_mapping
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import validate_proposal_capability_metadata

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ProposalCapabilityContract',
    'ProposalCapabilityEntry',
    'empty_proposal_capability_sections',
    'parse_proposal_capability_sections',
    'read_proposal_capability_contract',
]

# ============================================================================
# Types and Constants
# ============================================================================

CAPABILITY_SECTION_RE = re.compile(
    r'(?ms)^#{{2,3}}\s+(?P<title>{0}|{1})\s*$'
    r'(?P<body>.*?)(?=^#{{2,3}}\s+|\Z)'.format(
        re.escape(NEW_CAPABILITIES_SECTION),
        re.escape(MODIFIED_CAPABILITIES_SECTION),
    )
)
CAPABILITY_BULLET_RE = re.compile(
    r'(?m)^-\s+(?:`(?P<quoted>[a-z0-9][a-z0-9-]*)`|(?P<plain>[a-z0-9][a-z0-9-]*))'
    r'(?:\s*:\s*(?P<meta>.+))?$'
)
PRIMARY_INVARIANT_RE = re.compile(
    r'primary invariant\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
SUBJECT_RE = re.compile(
    r'subject\s*=\s*`?(?P<value>[a-z0-9][a-z0-9._/-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)
REUSE_RE = re.compile(
    r'reuse\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
CHANGE_RE = re.compile(
    r'change\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
REASON_RE = re.compile(
    r'reason\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
    re.IGNORECASE,
)
VIA_RE = re.compile(
    r'via\s*=\s*`?(?P<value>[a-z0-9][a-z0-9-]*)`?(?:\s*;|$)',
    re.IGNORECASE,
)


@frozen
class ProposalCapabilityEntry:
    """One parsed capability bullet from a proposal.

    Attributes:
        section (str): Stored `section` value.
        capability (str): Stored `capability` value.
        metadata (str): Stored `metadata` value.
        primary_invariant (Optional[str]): Stored `primary_invariant` value.
        change (Optional[str]): Stored `change` value.
        reason (Optional[str]): Stored `reason` value.
        subject (Optional[str]): Stored `subject` value.
        reuse (Optional[str]): Stored `reuse` value.
        via (Optional[str]): Stored `via` value.
        dynamic_facets (Dict[str, Tuple[str, ...]]): Stored `dynamic_facets` value.
    """

    section: str
    capability: str
    metadata: str
    primary_invariant: Optional[str]
    change: Optional[str]
    reason: Optional[str]
    subject: Optional[str]
    reuse: Optional[str]
    via: Optional[str]
    dynamic_facets: Dict[str, Tuple[str, ...]]


@frozen
class ProposalCapabilityContract:
    """Parsed and validated proposal capability contract for one proposal file.

    Attributes:
        exists (bool): Whether the target proposal file exists.
        sections (Dict[str, Tuple[ProposalCapabilityEntry, ...]]): Parsed entries by section.
        section_capabilities (Dict[str, Tuple[str, ...]]): Parsed capability names by section.
        seen_titles (Tuple[str, ...]): Section titles present in the proposal.
        issues (Tuple[str, ...]): Aggregated parse and validation diagnostics.
    """

    exists: bool
    sections: Dict[str, Tuple[ProposalCapabilityEntry, ...]] = field(factory=dict)
    section_capabilities: Dict[str, Tuple[str, ...]] = field(factory=dict)
    seen_titles: Tuple[str, ...] = ()
    issues: Tuple[str, ...] = ()


# ============================================================================
# Public API
# ============================================================================


def empty_proposal_capability_sections() -> Dict[str, Tuple[ProposalCapabilityEntry, ...]]:
    """Return the canonical empty proposal capability section mapping.

    Returns:
        Dict[str, Tuple[ProposalCapabilityEntry, ...]]: Computed result.
    """
    return {NEW_CAPABILITIES_SECTION: (), MODIFIED_CAPABILITIES_SECTION: ()}


def parse_proposal_capability_sections(
    text: str,
) -> Tuple[Dict[str, Tuple[ProposalCapabilityEntry, ...]], Tuple[str, ...], Tuple[str, ...]]:
    """Parse proposal capability sections into structured entries.

    Args:
        text (str): Value for `text`.

    Returns:
        Tuple[Dict[str, Tuple[ProposalCapabilityEntry, ...]], Tuple[str, ...], Tuple[str, ...]]: Computed result.
    """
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
                    via=_optional_match_value(VIA_RE, metadata),
                    dynamic_facets=parse_dynamic_facet_metadata(metadata),
                )
            )
        sections[title] = tuple(entries)
    return sections, tuple(seen_titles), tuple(errors)


def read_proposal_capability_contract(
    proposal_path: Path,
) -> ProposalCapabilityContract:
    """Read and validate one proposal capability contract.

    Args:
        proposal_path (Path): Value for `proposal_path`.

    Returns:
        ProposalCapabilityContract: Computed result.
    """
    sections = empty_proposal_capability_sections()
    if not proposal_path.is_file():
        return ProposalCapabilityContract(
            exists=False,
            sections=sections,
            section_capabilities=_section_capabilities(sections),
        )

    text = read_text(proposal_path, encoding='utf-8')
    parsed_sections, seen_titles, parse_errors = parse_proposal_capability_sections(text)
    sections = _complete_section_mapping(parsed_sections)
    issues = _validate_proposal_contract(
        sections=sections,
        seen_titles=seen_titles,
        parse_errors=parse_errors,
    )
    return ProposalCapabilityContract(
        exists=True,
        sections=sections,
        section_capabilities=_section_capabilities(sections),
        seen_titles=seen_titles,
        issues=tuple(issues),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _complete_section_mapping(
    sections: Dict[str, Tuple[ProposalCapabilityEntry, ...]],
) -> Dict[str, Tuple[ProposalCapabilityEntry, ...]]:
    """Return parsed sections with the required keys always present.

    Args:
        sections (Dict[str, Tuple[ProposalCapabilityEntry, ...]]): Value for `sections`.

    Returns:
        Dict[str, Tuple[ProposalCapabilityEntry, ...]]: Computed result.
    """
    complete = empty_proposal_capability_sections()
    complete.update(sections)
    return complete


def _section_capabilities(
    sections: Dict[str, Tuple[ProposalCapabilityEntry, ...]],
) -> Dict[str, Tuple[str, ...]]:
    """Return ordered capability names per section.

    Args:
        sections (Dict[str, Tuple[ProposalCapabilityEntry, ...]]): Value for `sections`.

    Returns:
        Dict[str, Tuple[str, ...]]: Computed result.
    """
    names: Dict[str, Tuple[str, ...]] = {}
    for title, entries in sections.items():
        ordered: List[str] = []
        for entry in entries:
            if entry.capability not in ordered:
                ordered.append(entry.capability)
        names[title] = tuple(ordered)
    return names


def _capability_bullet_blocks(body: str) -> Tuple[str, ...]:
    """Return logical capability bullets with wrapped continuation lines merged.

    Args:
        body (str): Raw section body text.

    Returns:
        Tuple[str, ...]: Logical bullet lines ready for regex parsing.
    """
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
        current = '{0} {1}'.format(current, stripped)
    if current is not None:
        bullets.append(current)
    return tuple(bullets)


def _validate_proposal_contract(
    *,
    sections: Dict[str, Tuple[ProposalCapabilityEntry, ...]],
    seen_titles: Tuple[str, ...],
    parse_errors: Tuple[str, ...],
) -> List[str]:
    """Return diagnostics for one parsed proposal capability contract.

    Args:
        sections (Dict[str, Tuple[ProposalCapabilityEntry, ...]]): Value for `sections`.
        seen_titles (Tuple[str, ...]): Value for `seen_titles`.
        parse_errors (Tuple[str, ...]): Value for `parse_errors`.

    Returns:
        List[str]: Computed result.
    """
    issues = ['proposal.md {0}'.format(issue) for issue in parse_errors]
    facet_axes = None
    facet_policy_issue = None

    try:
        facet_axes = load_dynamic_facet_axes()
    except (TypeError, ValueError) as exc:
        facet_policy_issue = f'proposal.md dynamic facet policy invalid: {exc}'

    for title, entries in sections.items():
        for entry in entries:
            issues.extend(
                validate_proposal_capability_metadata(
                    section=title,
                    capability=entry.capability,
                    metadata=entry.metadata,
                )
            )
            if facet_axes is None:
                continue
            for issue in validate_dynamic_facet_mapping(entry.dynamic_facets, axes=facet_axes):
                issues.append(
                    'capability `{0}` has invalid dynamic facet metadata: {1}'.format(
                        entry.capability,
                        issue,
                    )
                )

    for title in (NEW_CAPABILITIES_SECTION, MODIFIED_CAPABILITIES_SECTION):
        if title not in seen_titles:
            issues.append(f'proposal.md missing {title} section')

    if facet_policy_issue is not None:
        issues.append(facet_policy_issue)

    return issues


def _optional_match_value(pattern: Pattern[str], text: str) -> Optional[str]:
    """Return one regex capture-group value, normalized to stripped text.

    Args:
        pattern (Pattern[str]): Value for `pattern`.
        text (str): Value for `text`.

    Returns:
        Optional[str]: Computed result.
    """
    match = pattern.search(text)
    if match is None:
        return None
    value = str(match.group('value') or '').strip()
    return value or None
