"""Shared OpenSpec proposal-routing parsing and derived routing-signal helpers.

Responsibility: Parse proposal capability metadata and derive advisory routing signals from
tracked active and archived OpenSpec changes.
Usage: Import from repo-local OpenSpec checks, evidence generators, or policy surfaces.
Boundary: Local file reads only when callers provide a repo root.
"""

# ============================================================================
# Imports
# ============================================================================

from dataclasses import dataclass
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_taxonomy import read_live_subcapability_aliases
from di_effect_tooling.repo.openspec_taxonomy import read_live_capability_taxonomy

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ARCHIVED_CHANGE_STATE',
    'ACTIVE_CHANGE_STATE',
    'ChangeRoutingEntry',
    'ProposalCapabilityEntry',
    'RoutingSignal',
    'active_change_dirs',
    'archived_change_dirs',
    'build_routing_signal_snapshot',
    'parse_proposal_capability_sections',
    'render_routing_signal_markdown',
    'read_change_routing_entries',
]

# ============================================================================
# Types and Constants
# ============================================================================

ACTIVE_CHANGE_STATE = 'active'
ARCHIVED_CHANGE_STATE = 'archived'
_CHANGES_ROOT = Path('openspec/changes')
_ARCHIVE_DIRNAME = 'archive'
CAPABILITY_SECTION_RE = re.compile(
    r'(?ms)^#{2,3}\s+(?P<title>New Capabilities|Modified Capabilities)\s*$'
    r'(?P<body>.*?)(?=^#{2,3}\s+|\Z)'
)
CAPABILITY_BULLET_RE = re.compile(
    r'(?m)^-\s+(?:`(?P<quoted>[a-z0-9][a-z0-9-]*)`|(?P<plain>[a-z0-9][a-z0-9-]*))'
    r'(?:\s*:\s*(?P<meta>.+))?$'
)
PRIMARY_INVARIANT_RE = re.compile(
    r'primary invariant\s*=\s*(?P<value>[^;]+?)(?:\s*;|$)',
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


@dataclass(frozen=True)
class ProposalCapabilityEntry:
    """One parsed capability bullet from a proposal."""

    section: str
    capability: str
    metadata: str
    primary_invariant: Optional[str]
    via: Optional[str]
    reason: Optional[str]


@dataclass(frozen=True)
class ChangeRoutingEntry:
    """One routed modified-capability entry from a tracked change proposal."""

    change_name: str
    state: str
    capability: str
    primary_invariant: Optional[str]
    via: Optional[str]
    proposal_path: str


@dataclass(frozen=True)
class RoutingSignal:
    """Derived advisory signal for one live sub-capability."""

    capability: str
    subcapability: str
    active_count: int
    archived_count: int
    total_count: int
    alias_normalized_count: int
    last_seen_change: Optional[str]
    last_seen_state: Optional[str]
    last_seen_proposal_path: Optional[str]

# ============================================================================
# Public API
# ============================================================================


def active_change_dirs(root: Path) -> Tuple[Path, ...]:
    """Return active OpenSpec change directories."""
    changes_root = root / _CHANGES_ROOT
    if not changes_root.is_dir():
        return ()
    folders: List[Path] = []
    for child in sorted(changes_root.iterdir()):
        if not child.is_dir() or child.name == _ARCHIVE_DIRNAME:
            continue
        folders.append(child)
    return tuple(folders)


def archived_change_dirs(root: Path) -> Tuple[Path, ...]:
    """Return archived OpenSpec change directories."""
    archive_root = root / _CHANGES_ROOT / _ARCHIVE_DIRNAME
    if not archive_root.is_dir():
        return ()
    folders: List[Path] = []
    for child in sorted(archive_root.iterdir()):
        if child.is_dir():
            folders.append(child)
    return tuple(folders)


def parse_proposal_capability_sections(
    text: str,
) -> Tuple[Dict[str, Tuple[ProposalCapabilityEntry, ...]], Tuple[str, ...], Tuple[str, ...]]:
    """Parse proposal capability sections into structured entries.

    Returns:
        tuple: ``(sections, seen_titles, errors)`` where ``sections`` maps section title to
        parsed entries.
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
        for raw_line in body.splitlines():
            line = raw_line.strip()
            if not line or not line.startswith('- '):
                continue
            bullet = CAPABILITY_BULLET_RE.match(line)
            if bullet is None:
                errors.append(f'{title}: invalid capability bullet: {line}')
                continue
            capability = bullet.group('quoted') or bullet.group('plain') or ''
            metadata = str(bullet.group('meta') or '').strip()
            entries.append(
                ProposalCapabilityEntry(
                    section=title,
                    capability=capability,
                    metadata=metadata,
                    primary_invariant=_optional_match_value(PRIMARY_INVARIANT_RE, metadata),
                    via=_optional_match_value(VIA_RE, metadata),
                    reason=_optional_match_value(REASON_RE, metadata),
                )
            )
        sections[title] = tuple(entries)
    return sections, tuple(seen_titles), tuple(errors)


def read_change_routing_entries(root: Path) -> Tuple[ChangeRoutingEntry, ...]:
    """Return routed proposal entries from active and archived changes."""
    entries: List[ChangeRoutingEntry] = []
    for state, folders in (
        (ACTIVE_CHANGE_STATE, active_change_dirs(root)),
        (ARCHIVED_CHANGE_STATE, archived_change_dirs(root)),
    ):
        for folder in folders:
            proposal_path = folder / 'proposal.md'
            if not proposal_path.is_file():
                continue
            sections, _, _ = parse_proposal_capability_sections(
                read_text(proposal_path, encoding='utf-8-sig', errors='replace')
            )
            for entry in sections.get('Modified Capabilities', ()):  # history is about live routes
                entries.append(
                    ChangeRoutingEntry(
                        change_name=folder.name,
                        state=state,
                        capability=entry.capability,
                        primary_invariant=entry.primary_invariant,
                        via=entry.via,
                        proposal_path=_relative_posix_path(root, proposal_path),
                    )
                )
    return tuple(entries)


def build_routing_signal_snapshot(root: Path) -> Dict[str, object]:
    """Build advisory routing signals from the live taxonomy and proposal history."""
    live_taxonomy = read_live_capability_taxonomy(root)
    live_aliases = read_live_subcapability_aliases(root)
    live_owner_by_subcap = {
        subcapability: capability
        for capability, subcapabilities in live_taxonomy.items()
        for subcapability in subcapabilities
    }
    alias_to_target: Dict[str, Tuple[str, str]] = {}
    for capability, per_capability in live_aliases.items():
        for canonical, aliases in per_capability.items():
            for alias in aliases:
                alias_to_target[alias] = (capability, canonical)
    signal_rows: Dict[str, Dict[str, object]] = {}
    for capability, subcapabilities in live_taxonomy.items():
        for subcapability in subcapabilities:
            signal_rows[subcapability] = {
                'capability': capability,
                'subcapability': subcapability,
                'active_count': 0,
                'archived_count': 0,
                'total_count': 0,
                'alias_normalized_count': 0,
                'last_seen_change': None,
                'last_seen_state': None,
                'last_seen_proposal_path': None,
            }

    routing_entries = read_change_routing_entries(root)
    unresolved_routes: List[Dict[str, object]] = []
    missing_via_entries: List[Dict[str, object]] = []
    entries_without_via = 0
    alias_normalized_entries = 0

    for entry in routing_entries:
        if not entry.via:
            entries_without_via += 1
            missing_via_entries.append(
                {
                    'change_name': entry.change_name,
                    'state': entry.state,
                    'capability': entry.capability,
                    'primary_invariant': entry.primary_invariant,
                    'proposal_path': entry.proposal_path,
                }
            )
            continue
        live_capability = live_owner_by_subcap.get(entry.via)
        normalized_alias = False
        canonical_subcapability = entry.via
        if live_capability is None and entry.state == ARCHIVED_CHANGE_STATE:
            alias_target = alias_to_target.get(entry.via)
            if alias_target is not None:
                live_capability, canonical_subcapability = alias_target
                normalized_alias = True
        if live_capability is None:
            unresolved_routes.append(
                {
                    'category': 'unknown_subcapability',
                    'change_name': entry.change_name,
                    'state': entry.state,
                    'capability': entry.capability,
                    'via': entry.via,
                    'proposal_path': entry.proposal_path,
                }
            )
            continue
        if live_capability != entry.capability:
            unresolved_routes.append(
                {
                    'category': 'mismatched_alias_owner' if normalized_alias else 'mismatched_live_owner',
                    'change_name': entry.change_name,
                    'state': entry.state,
                    'capability': entry.capability,
                    'via': entry.via,
                    'current_live_capability': live_capability,
                    'canonical_subcapability': canonical_subcapability,
                    'proposal_path': entry.proposal_path,
                }
            )
            continue
        row = signal_rows[canonical_subcapability]
        state_key = '{0}_count'.format(entry.state)
        row[state_key] = int(row[state_key]) + 1
        row['total_count'] = int(row['total_count']) + 1
        if normalized_alias:
            row['alias_normalized_count'] = int(row['alias_normalized_count']) + 1
            alias_normalized_entries += 1
        if _is_later_entry(entry, row):
            row['last_seen_change'] = entry.change_name
            row['last_seen_state'] = entry.state
            row['last_seen_proposal_path'] = entry.proposal_path

    signals = tuple(
        RoutingSignal(
            capability=str(row['capability']),
            subcapability=str(row['subcapability']),
            active_count=int(row['active_count']),
            archived_count=int(row['archived_count']),
            total_count=int(row['total_count']),
            alias_normalized_count=int(row['alias_normalized_count']),
            last_seen_change=_optional_text(row['last_seen_change']),
            last_seen_state=_optional_text(row['last_seen_state']),
            last_seen_proposal_path=_optional_text(row['last_seen_proposal_path']),
        )
        for row in sorted(
            signal_rows.values(),
            key=lambda item: (str(item['capability']), str(item['subcapability'])),
        )
    )

    used_live_subcapabilities = sum(1 for signal in signals if signal.total_count > 0)
    return {
        'summary': {
            'live_capabilities': len(live_taxonomy),
            'live_subcapabilities': len(signal_rows),
            'active_changes_scanned': len(active_change_dirs(root)),
            'archived_changes_scanned': len(archived_change_dirs(root)),
            'proposal_entries_scanned': len(routing_entries),
            'entries_without_via': entries_without_via,
            'resolved_entries': sum(signal.total_count for signal in signals),
            'alias_normalized_entries': alias_normalized_entries,
            'unresolved_routes': len(unresolved_routes),
            'used_live_subcapabilities': used_live_subcapabilities,
            'unused_live_subcapabilities': len(signal_rows) - used_live_subcapabilities,
        },
        'signals': [
            {
                'capability': signal.capability,
                'subcapability': signal.subcapability,
                'active_count': signal.active_count,
                'archived_count': signal.archived_count,
                'total_count': signal.total_count,
                'alias_normalized_count': signal.alias_normalized_count,
                'last_seen_change': signal.last_seen_change,
                'last_seen_state': signal.last_seen_state,
                'last_seen_proposal_path': signal.last_seen_proposal_path,
            }
            for signal in signals
        ],
        'history_gaps': {
            'live_subcapabilities_without_history': [
                signal.subcapability for signal in signals if signal.total_count == 0
            ],
            'entries_without_via': missing_via_entries,
        },
        'unresolved_routes': unresolved_routes,
    }


def render_routing_signal_markdown(snapshot: Dict[str, object]) -> str:
    """Render one markdown summary for a routing-signal snapshot."""
    summary = snapshot.get('summary') if isinstance(snapshot, dict) else {}
    signals = snapshot.get('signals') if isinstance(snapshot, dict) else []
    gaps = snapshot.get('history_gaps') if isinstance(snapshot, dict) else {}
    unresolved = snapshot.get('unresolved_routes') if isinstance(snapshot, dict) else []
    lines = [
        '# OpenSpec Routing Signals',
        '',
        '- Live capabilities: {0}'.format(int(_dict_int(summary, 'live_capabilities'))),
        '- Live sub-capabilities: {0}'.format(int(_dict_int(summary, 'live_subcapabilities'))),
        '- Active changes scanned: {0}'.format(int(_dict_int(summary, 'active_changes_scanned'))),
        '- Archived changes scanned: {0}'.format(int(_dict_int(summary, 'archived_changes_scanned'))),
        '- Proposal entries scanned: {0}'.format(int(_dict_int(summary, 'proposal_entries_scanned'))),
        '- Resolved entries: {0}'.format(int(_dict_int(summary, 'resolved_entries'))),
        '- Alias-normalized entries: {0}'.format(
            int(_dict_int(summary, 'alias_normalized_entries'))
        ),
        '- Entries without `via=`: {0}'.format(int(_dict_int(summary, 'entries_without_via'))),
        '- Unresolved routes: {0}'.format(int(_dict_int(summary, 'unresolved_routes'))),
        '- Live sub-capabilities without history: {0}'.format(
            int(_dict_int(summary, 'unused_live_subcapabilities'))
        ),
        '',
        '## Live Coverage',
        '',
        '| Capability | Sub-capability | Active | Archived | Total | Alias-Normalized | Last Seen |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    if isinstance(signals, list):
        for item in signals:
            if not isinstance(item, dict):
                continue
            last_seen_state = _optional_text(item.get('last_seen_state'))
            last_seen_change = _optional_text(item.get('last_seen_change'))
            if last_seen_state and last_seen_change:
                last_seen = '{0}:{1}'.format(last_seen_state, last_seen_change)
            else:
                last_seen = 'none'
            lines.append(
                '| `{0}` | `{1}` | {2} | {3} | {4} | {5} | {6} |'.format(
                    str(item.get('capability') or ''),
                    str(item.get('subcapability') or ''),
                    int(_dict_int(item, 'active_count')),
                    int(_dict_int(item, 'archived_count')),
                    int(_dict_int(item, 'total_count')),
                    int(_dict_int(item, 'alias_normalized_count')),
                    last_seen,
                )
            )
    missing = []
    missing_entries = []
    if isinstance(gaps, dict):
        missing = [str(item) for item in gaps.get('live_subcapabilities_without_history', [])]
        missing_entries = gaps.get('entries_without_via', [])
    lines.extend(['', '## No-History Live Sub-capabilities', ''])
    if missing:
        for item in missing:
            lines.append('- `{0}`'.format(item))
    else:
        lines.append('- None.')
    lines.extend(['', '## Pre-routing Metadata Gaps', ''])
    if isinstance(missing_entries, list) and missing_entries:
        for item in missing_entries:
            if not isinstance(item, dict):
                continue
            lines.append(
                '- `{0}` in `{1}` ({2}) has no `via=` metadata.'.format(
                    str(item.get('capability') or ''),
                    str(item.get('change_name') or ''),
                    str(item.get('state') or ''),
                )
            )
    else:
        lines.append('- None.')
    lines.extend(['', '## Unresolved Routes', ''])
    if isinstance(unresolved, list) and unresolved:
        for item in unresolved:
            if not isinstance(item, dict):
                continue
            lines.append(
                '- `{0}` via `{1}` in `{2}` ({3}) [{4}]'.format(
                    str(item.get('capability') or ''),
                    str(item.get('via') or ''),
                    str(item.get('change_name') or ''),
                    str(item.get('state') or ''),
                    str(item.get('category') or ''),
                )
            )
    else:
        lines.append('- None.')
    return '\n'.join(lines).rstrip() + '\n'

# ============================================================================
# Internal helpers
# ============================================================================


def _optional_match_value(pattern: re.Pattern[str], text: str) -> Optional[str]:
    """Return one normalized regex capture or ``None``."""
    match = pattern.search(str(text or '').strip())
    if match is None:
        return None
    value = str(match.group('value') or '').strip()
    return value or None


def _relative_posix_path(root: Path, path: Path) -> str:
    """Return one repo-relative POSIX path."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def _is_later_entry(entry: ChangeRoutingEntry, row: Dict[str, object]) -> bool:
    """Return whether one change entry should replace the recorded last-seen marker."""
    current_state = _optional_text(row.get('last_seen_state'))
    current_change = _optional_text(row.get('last_seen_change'))
    if current_state is None or current_change is None:
        return True
    return _entry_sort_key(entry.state, entry.change_name) > _entry_sort_key(
        current_state,
        current_change,
    )


def _entry_sort_key(state: str, change_name: str) -> Tuple[int, str]:
    """Return one sortable key for last-seen comparisons."""
    state_rank = 1 if str(state) == ACTIVE_CHANGE_STATE else 0
    return (state_rank, str(change_name))


def _optional_text(value: object) -> Optional[str]:
    """Return stripped text or ``None`` when blank."""
    text = str(value or '').strip()
    return text or None


def _dict_int(payload: object, key: str) -> int:
    """Return one integer field from a JSON-like mapping."""
    if not isinstance(payload, dict):
        return 0
    try:
        return int(payload.get(key, 0))
    except (TypeError, ValueError):
        return 0
