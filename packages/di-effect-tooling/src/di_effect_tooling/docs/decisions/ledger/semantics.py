"""Shared ADR/DEC decision-ledger semantics.

Responsibility: centralize change-class, version-bump, and impact-text rules for ADR/DEC ledgers.
Usage: imported by authoring commands, ledger validation, and diff-aware guards.
Boundary: semantic policy only; Markdown parsing and file mutation stay in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

LEDGER_COLUMNS = ('Version', 'Date', 'Change Class', 'Authority Delta', 'Impact', 'Evidence')
CHANGE_CLASSES = frozenset({'Accepted', 'Amended', 'Clarified', 'Mechanized', 'Superseded'})
SEMANTIC_CHANGE_CLASSES = frozenset({'Amended', 'Clarified', 'Mechanized', 'Superseded'})
BUMP_STRATEGIES = frozenset({'minor', 'major'})
MAJOR_BUMP_CLASSES = frozenset({'Amended', 'Superseded'})
VERSION_RE = re.compile(r'^\d+\.\d+$')
_MIN_IMPACT_WORDS = 5
_GENERIC_IMPACTS = frozenset(
    {
        'impact',
        'n/a',
        'na',
        'none',
        'tbd',
        'todo',
        'same',
        'no impact',
        'not applicable',
    }
)
_IMPACT_DEFAULTS = {
    'Accepted': 'Establishes initial authority for the declared decision scope.',
    'Amended': 'Changes the active ruling while preserving the decision identity.',
    'Clarified': 'Narrows interpretation without expanding the decision authority.',
    'Mechanized': 'Binds the ruling to enforcement, generated surfaces, or proof.',
    'Superseded': 'Transfers current authority to the superseding decision record.',
}

# ============================================================================
# Public API
# ============================================================================


def normalize_bump(value: object) -> str:
    """Return a normalized semantic bump strategy."""
    token = str(value or '').strip().lower()
    return token or 'minor'


def next_semantic_version(current_version: str, *, bump: str = 'minor') -> str:
    """Return the canonical next version for ``current_version`` and ``bump``."""
    major, minor = _parse_version(current_version)
    if normalize_bump(bump) == 'major':
        return f'{major + 1}.0'
    return f'{major}.{minor + 1}'


def semantic_version_findings(
    record_id: str,
    *,
    current_version: str,
    next_version: str,
    change_class: str,
    bump: str = 'minor',
) -> List[str]:
    """Return semantic version-transition findings for one ledger update."""
    findings: List[str] = []
    normalized_bump = normalize_bump(bump)
    if normalized_bump not in BUMP_STRATEGIES:
        findings.append(f'{record_id}: --bump must be minor or major')
    if change_class not in CHANGE_CLASSES:
        findings.append(f'{record_id}: --change-class {change_class} is not allowed')
        return findings
    if change_class == 'Accepted':
        findings.append(f'{record_id}: Accepted is only valid for the initial 1.0 ledger row')
        return findings
    if change_class not in SEMANTIC_CHANGE_CLASSES:
        return findings
    if normalized_bump == 'major' and change_class not in MAJOR_BUMP_CLASSES:
        findings.append(
            f'{record_id}: {change_class} changes must use --bump minor; major is reserved for Amended or Superseded authority breaks'
        )
    if not (VERSION_RE.match(current_version or '') and VERSION_RE.match(next_version or '')):
        return findings
    expected = next_semantic_version(current_version, bump=normalized_bump)
    if next_version != expected:
        findings.append(
            f'{record_id}: --version {next_version} must match canonical {normalized_bump} bump {expected} from {current_version}'
        )
    return findings


def initial_ledger_findings(
    record_id: str,
    *,
    version: str,
    change_class: str,
) -> List[str]:
    """Return findings for an initial decision-ledger row."""
    findings: List[str] = []
    if version != '1.0':
        findings.append(f'{record_id}: initial Decision Version must be 1.0')
    if change_class != 'Accepted':
        findings.append(f'{record_id}: initial ledger class must be Accepted')
    return findings


def default_impact(change_class: str, authority_delta: str = '') -> str:
    """Return stable fallback impact text for one ledger change class."""
    base = _IMPACT_DEFAULTS.get(change_class, 'Records the decision authority impact.')
    delta = str(authority_delta or '').strip().rstrip('.')
    if not delta:
        return base
    return '{} {}'.format(base, delta[:1].lower() + delta[1:] + '.')


def impact_quality_findings(label: str, impact: str) -> List[str]:
    """Return impact-text quality findings."""
    token = str(impact or '').strip()
    if not token:
        return [f'{label} impact must be non-empty']
    if token.lower().rstrip('.') in _GENERIC_IMPACTS:
        return [f'{label} impact must describe the concrete downstream authority or review effect']
    if len(token.split()) < _MIN_IMPACT_WORDS:
        return [f'{label} impact must be specific enough for changelog and trace review']
    return []


def impact_added_without_core_change(
    old_rows: Sequence[object], new_rows: Sequence[object]
) -> bool:
    """Return whether a diff only adds missing impact text to existing ledger rows."""
    if len(old_rows) != len(new_rows):
        return False
    for old, new in zip(old_rows, new_rows):
        if _ledger_core_tuple(old) != _ledger_core_tuple(new):
            return False
        old_impact = str(getattr(old, 'impact', '') or '').strip()
        new_impact = str(getattr(new, 'impact', '') or '').strip()
        if old_impact and old_impact != new_impact:
            return False
        if not new_impact:
            return False
    return True


def class_counts(rows: Sequence[object]) -> Dict[str, int]:
    """Return ledger event counts by change class."""
    counts: Dict[str, int] = {}
    for row in rows:
        change_class = str(getattr(row, 'change_class', '') or '')
        counts[change_class] = counts.get(change_class, 0) + 1
    return counts


# ============================================================================
# Private Helpers
# ============================================================================


def _parse_version(value: str) -> Tuple[int, int]:
    """Parse a ``major.minor`` semantic decision version."""
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _ledger_core_tuple(row: object) -> Tuple[str, str, str, str, str]:
    """Return the non-impact ledger identity tuple for guard comparisons."""
    return (
        str(getattr(row, 'version', '') or ''),
        str(getattr(row, 'date', '') or ''),
        str(getattr(row, 'change_class', '') or ''),
        str(getattr(row, 'authority_delta', '') or ''),
        str(getattr(row, 'evidence', '') or ''),
    )
