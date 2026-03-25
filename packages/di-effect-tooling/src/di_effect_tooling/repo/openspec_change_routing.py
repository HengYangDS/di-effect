"""Shared OpenSpec routing parsing and advisory signal helpers.

Responsibility: Parse proposal metadata and derive routing signals for OpenSpec changes.
Usage: Import from repo-local OpenSpec checks, evidence generators, or policy surfaces.
Boundary: Local file reads only when callers provide a repo root.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import define
from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.openspec_capability_profiles import capability_alias_map
from di_effect_tooling.repo.openspec_capability_profiles import load_capability_families
from di_effect_tooling.repo.openspec_capability_profiles import load_capability_family_catalog
from di_effect_tooling.repo.openspec_capability_profiles import load_openspec_capability_profiles
from di_effect_tooling.repo.openspec_capability_profiles import validate_capability_profiles
from di_effect_tooling.repo.openspec_dynamic_facets import load_dynamic_facet_axes
from di_effect_tooling.repo.openspec_dynamic_facets import parse_dynamic_facet_metadata
from di_effect_tooling.repo.openspec_dynamic_facets import validate_dynamic_facet_mapping
from di_effect_tooling.repo.openspec_history_normalization import HISTORICAL_ROUTE_AMBIGUOUS
from di_effect_tooling.repo.openspec_history_normalization import HISTORICAL_ROUTE_OUT_OF_TAXONOMY
from di_effect_tooling.repo.openspec_history_normalization import normalize_historical_facets
from di_effect_tooling.repo.openspec_history_normalization import normalize_historical_route
from di_effect_tooling.repo.openspec_taxonomy import read_live_capability_catalog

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
        via (Optional[str]): Stored `via` value.
        dynamic_facets (Dict[str, Tuple[str, ...]]): Stored `dynamic_facets` value.
    """

    section: str
    capability: str
    metadata: str
    primary_invariant: Optional[str]
    change: Optional[str]
    reason: Optional[str]
    via: Optional[str]
    dynamic_facets: Dict[str, Tuple[str, ...]]


@frozen
class ChangeRoutingEntry:
    """One routed capability entry from a tracked change proposal.

    Attributes:
        change_name (str): Stored `change_name` value.
        state (str): Stored `state` value.
        section (str): Stored `section` value.
        capability (str): Stored `capability` value.
        normalized_capability (Optional[str]): Stored `normalized_capability` value.
        primary_invariant (Optional[str]): Stored `primary_invariant` value.
        change (Optional[str]): Stored `change` value.
        reason (Optional[str]): Stored `reason` value.
        via (Optional[str]): Stored `via` value.
        dynamic_facets (Dict[str, Tuple[str, ...]]): Stored `dynamic_facets` value.
        facet_issues (Tuple[str, ...]): Stored `facet_issues` value.
        proposal_path (str): Stored `proposal_path` value.
        route_resolution (str): Stored `route_resolution` value.
        route_resolution_reason (Optional[str]): Stored `route_resolution_reason` value.
        route_resolution_candidates (Tuple[str, ...]): Stored `route_resolution_candidates` value.
        historical_facet_normalized (bool): Stored `historical_facet_normalized` value.
        legacy_via_normalized (bool): Stored `legacy_via_normalized` value.
        alias_normalized (bool): Stored `alias_normalized` value.
        historical_rule_normalized (bool): Stored `historical_rule_normalized` value.
    """

    change_name: str
    state: str
    section: str
    capability: str
    normalized_capability: Optional[str]
    primary_invariant: Optional[str]
    change: Optional[str]
    reason: Optional[str]
    via: Optional[str]
    dynamic_facets: Dict[str, Tuple[str, ...]]
    facet_issues: Tuple[str, ...]
    proposal_path: str
    route_resolution: str
    route_resolution_reason: Optional[str]
    route_resolution_candidates: Tuple[str, ...]
    historical_facet_normalized: bool
    legacy_via_normalized: bool
    alias_normalized: bool
    historical_rule_normalized: bool


@frozen
class RoutingSignal:
    """Derived advisory signal for one live capability.

    Attributes:
        capability (str): Stored `capability` value.
        family (Optional[str]): Stored `family` value.
        owner_object (Optional[str]): Stored `owner_object` value.
        primary_invariant (Optional[str]): Stored `primary_invariant` value.
        routing_question (Optional[str]): Stored `routing_question` value.
        decision_axes (Tuple[str, ...]): Stored `decision_axes` value.
        active_count (int): Stored `active_count` value.
        archived_count (int): Stored `archived_count` value.
        total_count (int): Stored `total_count` value.
        non_direct_resolution_count (int): Stored `non_direct_resolution_count` value.
        legacy_via_normalized_count (int): Stored `legacy_via_normalized_count` value.
        alias_normalized_count (int): Stored `alias_normalized_count` value.
        historical_rule_normalized_count (int): Stored `historical_rule_normalized_count` value.
        last_seen_change (Optional[str]): Stored `last_seen_change` value.
        last_seen_state (Optional[str]): Stored `last_seen_state` value.
        last_seen_proposal_path (Optional[str]): Stored `last_seen_proposal_path` value.
    """

    capability: str
    family: Optional[str]
    owner_object: Optional[str]
    primary_invariant: Optional[str]
    routing_question: Optional[str]
    decision_axes: Tuple[str, ...]
    active_count: int
    archived_count: int
    total_count: int
    non_direct_resolution_count: int
    legacy_via_normalized_count: int
    alias_normalized_count: int
    historical_rule_normalized_count: int
    last_seen_change: Optional[str]
    last_seen_state: Optional[str]
    last_seen_proposal_path: Optional[str]


# ============================================================================
# Public API
# ============================================================================


def active_change_dirs(root: Path) -> Tuple[Path, ...]:
    """Return active OpenSpec change directories.

    Args:
        root (Path): Value for `root`.

    Returns:
        Tuple[Path, ...]: Computed result.
    """
    changes_root = root / _CHANGES_ROOT
    if not changes_root.is_dir():
        return ()
    folders: List[Path] = []
    for child in sorted(changes_root.iterdir()):
        if child.is_dir() and child.name != _ARCHIVE_DIRNAME:
            folders.append(child)
    return tuple(folders)


def archived_change_dirs(root: Path) -> Tuple[Path, ...]:
    """Return archived OpenSpec change directories.

    Args:
        root (Path): Value for `root`.

    Returns:
        Tuple[Path, ...]: Computed result.
    """
    archive_root = root / _CHANGES_ROOT / _ARCHIVE_DIRNAME
    if not archive_root.is_dir():
        return ()
    return tuple(child for child in sorted(archive_root.iterdir()) if child.is_dir())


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
                    change=_optional_match_value(CHANGE_RE, metadata),
                    reason=_optional_match_value(REASON_RE, metadata),
                    via=_optional_match_value(VIA_RE, metadata),
                    dynamic_facets=parse_dynamic_facet_metadata(metadata),
                )
            )
        sections[title] = tuple(entries)
    return sections, tuple(seen_titles), tuple(errors)


def read_change_routing_entries(root: Path) -> Tuple[ChangeRoutingEntry, ...]:
    """Return routed proposal entries from active and archived changes.

    Args:
        root (Path): Value for `root`.

    Returns:
        Tuple[ChangeRoutingEntry, ...]: Computed result.
    """
    live_capabilities = set(read_live_capability_catalog(root))
    alias_map = capability_alias_map(load_openspec_capability_profiles(root))
    entries: List[ChangeRoutingEntry] = []
    for state, folders in (
        (ACTIVE_CHANGE_STATE, active_change_dirs(root)),
        (ARCHIVED_CHANGE_STATE, archived_change_dirs(root)),
    ):
        for folder in folders:
            proposal_path = folder / 'proposal.md'
            if not proposal_path.is_file():
                continue
            proposal_text = read_text(proposal_path, encoding='utf-8-sig', errors='replace')
            sections, _, _ = parse_proposal_capability_sections(proposal_text)
            entries.extend(
                _routing_entries_for_folder(
                    root=root,
                    folder=folder,
                    state=state,
                    sections=sections,
                    live_capabilities=live_capabilities,
                    alias_map=alias_map,
                )
            )
    return tuple(entries)


def build_routing_signal_snapshot(root: Path) -> Dict[str, object]:
    """Build advisory routing signals from the live taxonomy and proposal history.

    Args:
        root (Path): Value for `root`.

    Returns:
        Dict[str, object]: Computed result.

    Raises:
        ValueError: If the tracked capability profiles fail validation.
    """
    live_catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    family_catalog = load_capability_family_catalog(root)
    profile_issues = validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=live_catalog,
        root=root,
    )
    if profile_issues:
        raise ValueError('; '.join(sorted(profile_issues)))
    families = tuple(sorted(family_catalog)) or load_capability_families(root)
    facet_registry = load_dynamic_facet_axes()
    accumulators = _build_accumulators(live_catalog, profiles)
    routing_entries = read_change_routing_entries(root)
    facet_counts: Dict[str, Dict[str, _FacetValueUsage]] = {axis: {} for axis in facet_registry}
    snapshot_state = _collect_routing_snapshot_state(
        routing_entries,
        accumulators=accumulators,
        facet_counts=facet_counts,
    )

    signals = tuple(
        accumulator.to_signal() for capability, accumulator in sorted(accumulators.items())
    )
    family_coverage = _build_family_coverage(
        signals,
        families=families,
        family_catalog=family_catalog,
    )
    facet_axes = _build_facet_axes(facet_counts, facet_registry)
    topology_health = _build_topology_health(
        signals,
        invalid_facet_entries=snapshot_state.invalid_facet_entries,
        ambiguous_routes=snapshot_state.ambiguous_routes,
        out_of_taxonomy_routes=snapshot_state.out_of_taxonomy_routes,
        unresolved_routes=snapshot_state.unresolved_routes,
    )
    summary = _build_routing_snapshot_summary(
        root,
        signals=signals,
        routing_entries=routing_entries,
        snapshot_state=snapshot_state,
        accumulators=accumulators,
        facet_registry=facet_registry,
        facet_axes=facet_axes,
        families=families,
        family_coverage=family_coverage,
        live_catalog=live_catalog,
    )
    return {
        'summary': summary,
        'signals': [_signal_payload(signal) for signal in signals],
        'history_gaps': {
            'live_capabilities_without_history': [
                signal.capability for signal in signals if signal.total_count == 0
            ],
            'entries_without_change': snapshot_state.missing_change_entries,
        },
        'family_coverage': family_coverage,
        'facet_coverage': {
            'axes': facet_axes,
        },
        'facet_issues': snapshot_state.invalid_facet_entries,
        'topology_health': topology_health,
        'history_exceptions': {
            'ambiguous_historical_routes': snapshot_state.ambiguous_routes,
            'out_of_taxonomy_routes': snapshot_state.out_of_taxonomy_routes,
        },
        'unresolved_routes': snapshot_state.unresolved_routes,
    }


def render_routing_signal_markdown(snapshot: Dict[str, object]) -> str:
    """Render one markdown summary for a routing-signal snapshot.

    Args:
        snapshot (Dict[str, object]): Value for `snapshot`.

    Returns:
        str: Computed result.
    """
    summary = _as_dict(snapshot.get('summary'))
    signals = _as_dict_list(snapshot.get('signals'))
    family_coverage = _as_dict_list(snapshot.get('family_coverage'))
    history_gaps = _as_dict(snapshot.get('history_gaps'))
    facet_coverage = _as_dict(snapshot.get('facet_coverage'))
    facet_issues = _as_dict_list(snapshot.get('facet_issues'))
    topology_health = _as_dict(snapshot.get('topology_health'))
    unresolved = _as_dict_list(snapshot.get('unresolved_routes'))

    lines = [
        '# OpenSpec Routing Signals',
        '',
        '- Live capabilities: {0}'.format(_dict_int(summary, 'live_capabilities')),
        '- Families declared: {0}'.format(_dict_int(summary, 'families_declared')),
        '- Families used: {0}'.format(_dict_int(summary, 'families_used')),
        '- Active changes scanned: {0}'.format(_dict_int(summary, 'active_changes_scanned')),
        '- Archived changes scanned: {0}'.format(_dict_int(summary, 'archived_changes_scanned')),
        '- Proposal entries scanned: {0}'.format(_dict_int(summary, 'proposal_entries_scanned')),
        '- Resolved entries: {0}'.format(_dict_int(summary, 'resolved_entries')),
        '- Legacy `via=` normalized entries: {0}'.format(
            _dict_int(summary, 'legacy_via_normalized_entries')
        ),
        '- Alias normalized entries: {0}'.format(_dict_int(summary, 'alias_normalized_entries')),
        '- Historical-rule normalized entries: {0}'.format(
            _dict_int(summary, 'historical_rule_normalized_entries')
        ),
        '- Historical facet normalizations: {0}'.format(
            _dict_int(summary, 'historical_facet_normalized_entries')
        ),
        '- Ambiguous historical entries: {0}'.format(
            _dict_int(summary, 'ambiguous_historical_entries')
        ),
        '- Out-of-taxonomy history entries: {0}'.format(
            _dict_int(summary, 'out_of_taxonomy_entries')
        ),
        '- Invalid facet entries: {0}'.format(_dict_int(summary, 'invalid_facet_entries')),
        '- Entries without `change=`: {0}'.format(_dict_int(summary, 'entries_without_change')),
        '- Entries with facets: {0}'.format(_dict_int(summary, 'entries_with_facets')),
        '- Unresolved routes: {0}'.format(_dict_int(summary, 'unresolved_routes')),
        '- Live capabilities without history: {0}'.format(
            _dict_int(summary, 'unused_live_capabilities')
        ),
        '',
    ]
    lines.extend(_render_signal_table(signals))
    lines.extend(['', '## Capability Routing Aids', ''])
    lines.extend(_render_routing_aids(signals))
    lines.extend(['', '## Family Coverage', ''])
    lines.extend(_render_family_coverage(family_coverage))
    lines.extend(['', '## Facet Coverage', ''])
    lines.extend(_render_facet_coverage(_as_dict_list(facet_coverage.get('axes'))))
    lines.extend(['', '## Topology Health', ''])
    lines.extend(_render_topology_health(topology_health))
    lines.extend(['', '## Metadata Gaps', ''])
    lines.extend(_render_metadata_gaps(_as_dict_list(history_gaps.get('entries_without_change'))))
    lines.extend(['', '## Facet Issues', ''])
    lines.extend(_render_facet_issues(facet_issues))
    lines.extend(['', '## Unresolved Routes', ''])
    lines.extend(_render_unresolved_routes(unresolved))
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


@define
class _RoutingAccumulator:
    """Mutable accumulator for one live capability signal row.

    Attributes:
        capability (str): Stored `capability` value.
        family (Optional[str]): Stored `family` value.
        owner_object (Optional[str]): Stored `owner_object` value.
        primary_invariant (Optional[str]): Stored `primary_invariant` value.
        routing_question (Optional[str]): Stored `routing_question` value.
        decision_axes (Tuple[str, ...]): Stored `decision_axes` value.
        active_count (int): Stored `active_count` value.
        archived_count (int): Stored `archived_count` value.
        total_count (int): Stored `total_count` value.
        non_direct_resolution_count (int): Stored `non_direct_resolution_count` value.
        legacy_via_normalized_count (int): Stored `legacy_via_normalized_count` value.
        alias_normalized_count (int): Stored `alias_normalized_count` value.
        historical_rule_normalized_count (int): Stored `historical_rule_normalized_count` value.
        last_seen_change (Optional[str]): Stored `last_seen_change` value.
        last_seen_state (Optional[str]): Stored `last_seen_state` value.
        last_seen_proposal_path (Optional[str]): Stored `last_seen_proposal_path` value.
    """

    capability: str
    family: Optional[str]
    owner_object: Optional[str]
    primary_invariant: Optional[str]
    routing_question: Optional[str]
    decision_axes: Tuple[str, ...] = ()
    active_count: int = 0
    archived_count: int = 0
    total_count: int = 0
    non_direct_resolution_count: int = 0
    legacy_via_normalized_count: int = 0
    alias_normalized_count: int = 0
    historical_rule_normalized_count: int = 0
    last_seen_change: Optional[str] = None
    last_seen_state: Optional[str] = None
    last_seen_proposal_path: Optional[str] = None

    def record(self, entry: ChangeRoutingEntry) -> None:
        """Update this accumulator from one normalized routing entry.

        Args:
            entry (ChangeRoutingEntry): Value for `entry`.
        """
        if entry.state == ACTIVE_CHANGE_STATE:
            self.active_count += 1
        else:
            self.archived_count += 1
        self.total_count += 1
        if entry.route_resolution != 'direct':
            self.non_direct_resolution_count += 1
        if entry.legacy_via_normalized:
            self.legacy_via_normalized_count += 1
        if entry.alias_normalized:
            self.alias_normalized_count += 1
        if entry.historical_rule_normalized:
            self.historical_rule_normalized_count += 1
        if _is_later_entry(entry, self):
            self.last_seen_change = entry.change_name
            self.last_seen_state = entry.state
            self.last_seen_proposal_path = entry.proposal_path

    def to_signal(self) -> RoutingSignal:
        """Freeze this accumulator into a routing-signal row.

        Returns:
            RoutingSignal: Computed result.
        """
        return RoutingSignal(
            capability=self.capability,
            family=self.family,
            owner_object=self.owner_object,
            primary_invariant=self.primary_invariant,
            routing_question=self.routing_question,
            decision_axes=self.decision_axes,
            active_count=self.active_count,
            archived_count=self.archived_count,
            total_count=self.total_count,
            non_direct_resolution_count=self.non_direct_resolution_count,
            legacy_via_normalized_count=self.legacy_via_normalized_count,
            alias_normalized_count=self.alias_normalized_count,
            historical_rule_normalized_count=self.historical_rule_normalized_count,
            last_seen_change=self.last_seen_change,
            last_seen_state=self.last_seen_state,
            last_seen_proposal_path=self.last_seen_proposal_path,
        )


@frozen
class _RouteResolution:
    """Internal normalized route resolution result.

    Attributes:
        normalized_capability (Optional[str]): Stored `normalized_capability` value.
        route_resolution (str): Stored `route_resolution` value.
        route_resolution_reason (Optional[str]): Stored `route_resolution_reason` value.
        route_resolution_candidates (Tuple[str, ...]): Stored `route_resolution_candidates` value.
        alias_normalized (bool): Stored `alias_normalized` value.
        legacy_via_normalized (bool): Stored `legacy_via_normalized` value.
        historical_rule_normalized (bool): Stored `historical_rule_normalized` value.
    """

    normalized_capability: Optional[str]
    route_resolution: str
    route_resolution_reason: Optional[str]
    route_resolution_candidates: Tuple[str, ...]
    alias_normalized: bool = False
    legacy_via_normalized: bool = False
    historical_rule_normalized: bool = False


@frozen
class _FacetResolution:
    """Internal normalized facet resolution result.

    Attributes:
        dynamic_facets (Dict[str, Tuple[str, ...]]): Stored `dynamic_facets` value.
        facet_issues (Tuple[str, ...]): Stored `facet_issues` value.
        historical_facet_normalized (bool): Stored `historical_facet_normalized` value.
    """

    dynamic_facets: Dict[str, Tuple[str, ...]]
    facet_issues: Tuple[str, ...]
    historical_facet_normalized: bool = False


@define
class _FacetValueUsage:
    """Accumulated usage for one facet value.

    Attributes:
        count (int): Stored `count` value.
        capabilities (Set[str]): Stored `capabilities` value.
    """

    count: int = 0
    capabilities: Set[str] = field(factory=set)


@define
class _RoutingSnapshotState:
    """Mutable advisory state accumulated across routing entries.

    Attributes:
        unresolved_routes (List[Dict[str, object]]): Stored `unresolved_routes` value.
        ambiguous_routes (List[Dict[str, object]]): Stored `ambiguous_routes` value.
        out_of_taxonomy_routes (List[Dict[str, object]]): Stored `out_of_taxonomy_routes` value.
        missing_change_entries (List[Dict[str, object]]): Stored `missing_change_entries` value.
        invalid_facet_entries (List[Dict[str, object]]): Stored `invalid_facet_entries` value.
        entries_without_change (int): Stored `entries_without_change` value.
        entries_with_facets (int): Stored `entries_with_facets` value.
        legacy_via_normalized_entries (int): Stored `legacy_via_normalized_entries` value.
        alias_normalized_entries (int): Stored `alias_normalized_entries` value.
        historical_rule_normalized_entries (int): Stored `historical_rule_normalized_entries` value.
        historical_facet_normalized_entries (int): Stored `historical_facet_normalized_entries` value.
    """

    unresolved_routes: List[Dict[str, object]] = field(factory=list)
    ambiguous_routes: List[Dict[str, object]] = field(factory=list)
    out_of_taxonomy_routes: List[Dict[str, object]] = field(factory=list)
    missing_change_entries: List[Dict[str, object]] = field(factory=list)
    invalid_facet_entries: List[Dict[str, object]] = field(factory=list)
    entries_without_change: int = 0
    entries_with_facets: int = 0
    legacy_via_normalized_entries: int = 0
    alias_normalized_entries: int = 0
    historical_rule_normalized_entries: int = 0
    historical_facet_normalized_entries: int = 0


def _routing_entries_for_folder(
    *,
    root: Path,
    folder: Path,
    state: str,
    sections: Mapping[str, Tuple[ProposalCapabilityEntry, ...]],
    live_capabilities: Set[str],
    alias_map: Mapping[str, str],
) -> List[ChangeRoutingEntry]:
    """Build routing entries for one change folder.

    Args:
        root (Path): Value for `root`.
        folder (Path): Value for `folder`.
        state (str): Value for `state`.
        sections (Mapping[str, Tuple[ProposalCapabilityEntry, ...]]): Value for `sections`.
        live_capabilities (Set[str]): Value for `live_capabilities`.
        alias_map (Mapping[str, str]): Value for `alias_map`.

    Returns:
        List[ChangeRoutingEntry]: Computed result.
    """
    entries: List[ChangeRoutingEntry] = []
    proposal_path = folder / 'proposal.md'
    proposal_rel = _relative_posix_path(root, proposal_path)
    facet_axes = load_dynamic_facet_axes()
    for section_name in ('New Capabilities', 'Modified Capabilities'):
        for entry in sections.get(section_name, ()):
            route_resolution = _normalize_capability(
                entry,
                state=state,
                live_capabilities=live_capabilities,
                alias_map=alias_map,
            )
            facet_resolution = _normalize_entry_facets(
                entry,
                state=state,
                facet_axes=facet_axes,
            )
            entries.append(
                ChangeRoutingEntry(
                    change_name=folder.name,
                    state=state,
                    section=section_name,
                    capability=entry.capability,
                    normalized_capability=route_resolution.normalized_capability,
                    primary_invariant=entry.primary_invariant,
                    change=entry.change,
                    reason=entry.reason,
                    via=entry.via,
                    dynamic_facets=facet_resolution.dynamic_facets,
                    facet_issues=facet_resolution.facet_issues,
                    proposal_path=proposal_rel,
                    route_resolution=route_resolution.route_resolution,
                    route_resolution_reason=route_resolution.route_resolution_reason,
                    route_resolution_candidates=route_resolution.route_resolution_candidates,
                    historical_facet_normalized=facet_resolution.historical_facet_normalized,
                    legacy_via_normalized=route_resolution.legacy_via_normalized,
                    alias_normalized=route_resolution.alias_normalized,
                    historical_rule_normalized=route_resolution.historical_rule_normalized,
                )
            )
    return entries


def _normalize_capability(
    entry: ProposalCapabilityEntry,
    *,
    state: str,
    live_capabilities: Set[str],
    alias_map: Mapping[str, str],
) -> _RouteResolution:
    """Resolve one capability entry to a live capability, when possible.

    Args:
        entry (ProposalCapabilityEntry): Value for `entry`.
        state (str): Value for `state`.
        live_capabilities (Set[str]): Value for `live_capabilities`.
        alias_map (Mapping[str, str]): Value for `alias_map`.

    Returns:
        _RouteResolution: Computed result.
    """
    normalized_direct, direct_alias = _resolve_live_capability(
        entry.capability,
        live_capabilities=live_capabilities,
        alias_map=alias_map,
    )
    if normalized_direct is not None:
        return _RouteResolution(
            normalized_capability=normalized_direct,
            route_resolution='alias' if direct_alias else 'direct',
            route_resolution_reason='normalized through declared live alias.'
            if direct_alias
            else 'matched live capability directly.',
            route_resolution_candidates=(),
            alias_normalized=direct_alias,
        )
    if entry.via is None:
        if state == ARCHIVED_CHANGE_STATE:
            historical = normalize_historical_route(entry.capability)
            return _historical_route_resolution(historical)
        return _RouteResolution(
            normalized_capability=None,
            route_resolution='unknown',
            route_resolution_reason=None,
            route_resolution_candidates=(),
        )
    normalized_via, via_alias = _resolve_live_capability(
        entry.via,
        live_capabilities=live_capabilities,
        alias_map=alias_map,
    )
    if normalized_via is not None:
        return _RouteResolution(
            normalized_capability=normalized_via,
            route_resolution='legacy-via',
            route_resolution_reason='normalized through legacy `via=` metadata.',
            route_resolution_candidates=(),
            alias_normalized=via_alias,
            legacy_via_normalized=True,
        )
    if state == ARCHIVED_CHANGE_STATE:
        historical = normalize_historical_route(
            entry.capability,
            legacy_via=entry.via,
        )
        return _historical_route_resolution(historical)
    return _RouteResolution(
        normalized_capability=None,
        route_resolution='unknown',
        route_resolution_reason=None,
        route_resolution_candidates=(),
    )


def _historical_route_resolution(
    resolution: object,
) -> _RouteResolution:
    """Convert one history-normalization result into local route metadata.

    Args:
        resolution (object): Value for `resolution`.

    Returns:
        _RouteResolution: Computed result.
    """
    disposition = str(getattr(resolution, 'disposition', '') or 'unknown')
    if disposition == 'normalize':
        return _RouteResolution(
            normalized_capability=_optional_text(getattr(resolution, 'target_capability', None)),
            route_resolution='historical-rule',
            route_resolution_reason=_optional_text(getattr(resolution, 'reason', None)),
            route_resolution_candidates=(),
            historical_rule_normalized=True,
        )
    if disposition == HISTORICAL_ROUTE_AMBIGUOUS:
        return _RouteResolution(
            normalized_capability=None,
            route_resolution='ambiguous-historical',
            route_resolution_reason=_optional_text(getattr(resolution, 'reason', None)),
            route_resolution_candidates=_tuple_text(
                getattr(resolution, 'candidate_capabilities', ())
            ),
        )
    if disposition == HISTORICAL_ROUTE_OUT_OF_TAXONOMY:
        return _RouteResolution(
            normalized_capability=None,
            route_resolution='out-of-taxonomy',
            route_resolution_reason=_optional_text(getattr(resolution, 'reason', None)),
            route_resolution_candidates=(),
        )
    return _RouteResolution(
        normalized_capability=None,
        route_resolution='unknown',
        route_resolution_reason=None,
        route_resolution_candidates=(),
    )


def _normalize_entry_facets(
    entry: ProposalCapabilityEntry,
    *,
    state: str,
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> _FacetResolution:
    """Normalize and validate one entry's facet metadata.

    Args:
        entry (ProposalCapabilityEntry): Value for `entry`.
        state (str): Value for `state`.
        facet_axes (Mapping[str, Tuple[str, ...]]): Value for `facet_axes`.

    Returns:
        _FacetResolution: Computed result.
    """
    mapping = dict(entry.dynamic_facets)
    issues: List[str] = []
    historical_facet_normalized = False
    if state == ARCHIVED_CHANGE_STATE and mapping:
        normalization = normalize_historical_facets(mapping)
        mapping = dict(normalization.mapping)
        historical_facet_normalized = bool(normalization.notes)
    issues.extend(validate_dynamic_facet_mapping(mapping, axes=facet_axes))
    if issues:
        mapping = {}
    return _FacetResolution(
        dynamic_facets={axis: tuple(values) for axis, values in mapping.items()},
        facet_issues=tuple(issues),
        historical_facet_normalized=historical_facet_normalized,
    )


def _resolve_live_capability(
    token: str,
    *,
    live_capabilities: Set[str],
    alias_map: Mapping[str, str],
) -> Tuple[Optional[str], bool]:
    """Resolve one raw token to a live capability and alias flag.

    Args:
        token (str): Value for `token`.
        live_capabilities (Set[str]): Value for `live_capabilities`.
        alias_map (Mapping[str, str]): Value for `alias_map`.

    Returns:
        Tuple[Optional[str], bool]: Computed result.
    """
    candidate = str(token or '').strip()
    if not candidate:
        return None, False
    if candidate in live_capabilities:
        return candidate, False
    alias_target = alias_map.get(candidate)
    if alias_target is None:
        return None, False
    return alias_target, True


def _build_accumulators(
    live_catalog: Mapping[str, str],
    profiles: Mapping[str, object],
) -> Dict[str, _RoutingAccumulator]:
    """Create empty accumulators for all live capabilities.

    Args:
        live_catalog (Mapping[str, str]): Value for `live_catalog`.
        profiles (Mapping[str, object]): Value for `profiles`.

    Returns:
        Dict[str, _RoutingAccumulator]: Computed result.
    """
    accumulators: Dict[str, _RoutingAccumulator] = {}
    for capability in sorted(live_catalog):
        entry = profiles.get(capability)
        accumulators[capability] = _RoutingAccumulator(
            capability=capability,
            family=_profile_text(entry, 'family'),
            owner_object=_profile_text(entry, 'owner_object'),
            primary_invariant=_profile_text(entry, 'primary_invariant'),
            routing_question=_profile_text(entry, 'routing_question'),
            decision_axes=_profile_tuple(entry, 'decision_axes'),
        )
    return accumulators


def _profile_text(entry: object, field: str) -> Optional[str]:
    """Read one string field from a capability profile, when available.

    Args:
        entry (object): Value for `entry`.
        field (str): Value for `field`.

    Returns:
        Optional[str]: Computed result.
    """
    value = getattr(entry, field, None)
    return _optional_text(value)


def _profile_tuple(entry: object, field: str) -> Tuple[str, ...]:
    """Read one tuple-of-strings field from a capability profile, when available.

    Args:
        entry (object): Value for `entry`.
        field (str): Value for `field`.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    value = getattr(entry, field, ())
    if not isinstance(value, tuple):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


def _update_facet_counts(
    facet_counts: Dict[str, Dict[str, _FacetValueUsage]],
    entry: ChangeRoutingEntry,
    capability: str,
) -> None:
    """Accumulate dynamic facet usage for one normalized routing entry.

    Args:
        facet_counts (Dict[str, Dict[str, _FacetValueUsage]]): Value for `facet_counts`.
        entry (ChangeRoutingEntry): Value for `entry`.
        capability (str): Value for `capability`.
    """
    for axis, values in entry.dynamic_facets.items():
        axis_bucket = facet_counts.setdefault(axis, {})
        for value in values:
            usage = axis_bucket.setdefault(value, _FacetValueUsage())
            usage.count += 1
            usage.capabilities.add(capability)


def _build_family_coverage(
    signals: Sequence[RoutingSignal],
    *,
    families: Sequence[str],
    family_catalog: Mapping[str, object],
) -> List[Dict[str, object]]:
    """Build one family-coverage payload list.

    Args:
        signals (Sequence[RoutingSignal]): Value for `signals`.
        families (Sequence[str]): Value for `families`.
        family_catalog (Mapping[str, object]): Value for `family_catalog`.

    Returns:
        List[Dict[str, object]]: Computed result.
    """
    grouped: Dict[str, List[RoutingSignal]] = {name: [] for name in families}
    for signal in signals:
        family = signal.family or 'unclassified'
        grouped.setdefault(family, []).append(signal)
    rows: List[Dict[str, object]] = []
    for family in sorted(grouped):
        items = grouped[family]
        rows.append(
            {
                'family': family,
                'description': _optional_text(
                    getattr(family_catalog.get(family), 'description', None)
                ),
                'live_capabilities': len(items),
                'used_capabilities': sum(1 for item in items if item.total_count > 0),
                'total_entries': sum(item.total_count for item in items),
            }
        )
    return rows


def _build_facet_axes(
    facet_counts: Mapping[str, Dict[str, _FacetValueUsage]],
    facet_registry: Mapping[str, Tuple[str, ...]],
) -> List[Dict[str, object]]:
    """Build facet-coverage payload rows.

    Args:
        facet_counts (Mapping[str, Dict[str, _FacetValueUsage]]): Value for `facet_counts`.
        facet_registry (Mapping[str, Tuple[str, ...]]): Value for `facet_registry`.

    Returns:
        List[Dict[str, object]]: Computed result.
    """
    axes: List[Dict[str, object]] = []
    for axis in sorted(facet_registry):
        values = facet_counts.get(axis, {})
        used_values: List[Dict[str, object]] = []
        entry_count = 0
        for value in sorted(values):
            usage = values[value]
            entry_count += usage.count
            used_values.append(
                {
                    'value': value,
                    'count': usage.count,
                    'capabilities': sorted(usage.capabilities),
                }
            )
        axes.append(
            {
                'axis': axis,
                'allowed_values': list(facet_registry[axis]),
                'entry_count': entry_count,
                'used_values': used_values,
            }
        )
    return axes


def _build_topology_health(
    signals: Sequence[RoutingSignal],
    *,
    invalid_facet_entries: Sequence[Dict[str, object]],
    ambiguous_routes: Sequence[Dict[str, object]],
    out_of_taxonomy_routes: Sequence[Dict[str, object]],
    unresolved_routes: Sequence[Dict[str, object]],
) -> Dict[str, object]:
    """Build an objective topology-health payload from routing signals.

    Args:
        signals (Sequence[RoutingSignal]): Value for `signals`.
        invalid_facet_entries (Sequence[Dict[str, object]]): Value for `invalid_facet_entries`.
        ambiguous_routes (Sequence[Dict[str, object]]): Value for `ambiguous_routes`.
        out_of_taxonomy_routes (Sequence[Dict[str, object]]): Value for `out_of_taxonomy_routes`.
        unresolved_routes (Sequence[Dict[str, object]]): Value for `unresolved_routes`.

    Returns:
        Dict[str, object]: Computed result.
    """
    no_history = [signal.capability for signal in signals if signal.total_count == 0]
    active_only = [
        {
            'capability': signal.capability,
            'active_count': signal.active_count,
            'archived_count': signal.archived_count,
        }
        for signal in signals
        if signal.active_count > 0 and signal.archived_count == 0
    ]
    legacy_heavy = []
    for signal in signals:
        direct_count = signal.total_count - signal.non_direct_resolution_count
        historical_count = signal.non_direct_resolution_count
        if signal.total_count > 0 and historical_count > direct_count:
            legacy_heavy.append(
                {
                    'capability': signal.capability,
                    'direct_count': direct_count,
                    'historical_count': historical_count,
                }
            )
    return {
        'live_capabilities_without_history': no_history,
        'active_only_capabilities': active_only,
        'history_normalization_heavy_capabilities': legacy_heavy,
        'history_exception_counts': {
            'ambiguous_historical_routes': len(ambiguous_routes),
            'out_of_taxonomy_routes': len(out_of_taxonomy_routes),
            'unknown_routes': len(
                [
                    row
                    for row in unresolved_routes
                    if str(row.get('category') or '')
                    not in (
                        'ambiguous-historical',
                        'out-of-taxonomy',
                    )
                ]
            ),
            'invalid_facet_entries': len(invalid_facet_entries),
        },
    }


def _collect_routing_snapshot_state(
    routing_entries: Sequence[ChangeRoutingEntry],
    *,
    accumulators: Mapping[str, _RoutingAccumulator],
    facet_counts: Dict[str, Dict[str, _FacetValueUsage]],
) -> _RoutingSnapshotState:
    """Accumulate advisory routing state across all entries.

    Args:
        routing_entries (Sequence[ChangeRoutingEntry]): Value for `routing_entries`.
        accumulators (Mapping[str, _RoutingAccumulator]): Value for `accumulators`.
        facet_counts (Dict[str, Dict[str, _FacetValueUsage]]): Value for `facet_counts`.

    Returns:
        _RoutingSnapshotState: Computed result.
    """
    state = _RoutingSnapshotState()
    for entry in routing_entries:
        _record_routing_entry(
            entry,
            state=state,
            accumulators=accumulators,
            facet_counts=facet_counts,
        )
    return state


def _record_routing_entry(
    entry: ChangeRoutingEntry,
    *,
    state: _RoutingSnapshotState,
    accumulators: Mapping[str, _RoutingAccumulator],
    facet_counts: Dict[str, Dict[str, _FacetValueUsage]],
) -> None:
    """Apply one routing entry to aggregate snapshot state.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.
        state (_RoutingSnapshotState): Value for `state`.
        accumulators (Mapping[str, _RoutingAccumulator]): Value for `accumulators`.
        facet_counts (Dict[str, Dict[str, _FacetValueUsage]]): Value for `facet_counts`.
    """
    if entry.section == 'Modified Capabilities' and not entry.change:
        state.entries_without_change += 1
        state.missing_change_entries.append(_missing_change_entry(entry))
    if entry.facet_issues:
        state.invalid_facet_entries.append(_invalid_facet_entry(entry))
    if entry.historical_facet_normalized:
        state.historical_facet_normalized_entries += 1
    normalized_capability = entry.normalized_capability
    if normalized_capability is None:
        _record_unresolved_route(entry, state=state)
        return
    accumulators[normalized_capability].record(entry)
    if entry.legacy_via_normalized:
        state.legacy_via_normalized_entries += 1
    if entry.alias_normalized:
        state.alias_normalized_entries += 1
    if entry.historical_rule_normalized:
        state.historical_rule_normalized_entries += 1
    if entry.dynamic_facets:
        state.entries_with_facets += 1
    _update_facet_counts(facet_counts, entry, normalized_capability)


def _record_unresolved_route(
    entry: ChangeRoutingEntry,
    *,
    state: _RoutingSnapshotState,
) -> None:
    """Record unresolved and history-exception routing payloads.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.
        state (_RoutingSnapshotState): Value for `state`.
    """
    if entry.route_resolution == 'ambiguous-historical':
        state.ambiguous_routes.append(_history_exception_entry(entry))
    elif entry.route_resolution == 'out-of-taxonomy':
        state.out_of_taxonomy_routes.append(_history_exception_entry(entry))
    state.unresolved_routes.append(_unresolved_route_entry(entry))


def _build_routing_snapshot_summary(
    root: Path,
    *,
    signals: Sequence[RoutingSignal],
    routing_entries: Sequence[ChangeRoutingEntry],
    snapshot_state: _RoutingSnapshotState,
    accumulators: Mapping[str, _RoutingAccumulator],
    facet_registry: Mapping[str, Tuple[str, ...]],
    facet_axes: Sequence[Dict[str, object]],
    families: Sequence[str],
    family_coverage: Sequence[Dict[str, object]],
    live_catalog: Mapping[str, str],
) -> Dict[str, int]:
    """Return the summary section for one routing snapshot.

    Args:
        root (Path): Value for `root`.
        signals (Sequence[RoutingSignal]): Value for `signals`.
        routing_entries (Sequence[ChangeRoutingEntry]): Value for `routing_entries`.
        snapshot_state (_RoutingSnapshotState): Value for `snapshot_state`.
        accumulators (Mapping[str, _RoutingAccumulator]): Value for `accumulators`.
        facet_registry (Mapping[str, Tuple[str, ...]]): Value for `facet_registry`.
        facet_axes (Sequence[Dict[str, object]]): Value for `facet_axes`.
        families (Sequence[str]): Value for `families`.
        family_coverage (Sequence[Dict[str, object]]): Value for `family_coverage`.
        live_catalog (Mapping[str, str]): Value for `live_catalog`.

    Returns:
        Dict[str, int]: Computed result.
    """
    used_live_capabilities = sum(1 for signal in signals if signal.total_count > 0)
    return {
        'live_capabilities': len(live_catalog),
        'active_changes_scanned': len(active_change_dirs(root)),
        'archived_changes_scanned': len(archived_change_dirs(root)),
        'proposal_entries_scanned': len(routing_entries),
        'entries_without_change': snapshot_state.entries_without_change,
        'resolved_entries': sum(signal.total_count for signal in signals),
        'legacy_via_normalized_entries': snapshot_state.legacy_via_normalized_entries,
        'alias_normalized_entries': snapshot_state.alias_normalized_entries,
        'historical_rule_normalized_entries': snapshot_state.historical_rule_normalized_entries,
        'historical_facet_normalized_entries': snapshot_state.historical_facet_normalized_entries,
        'ambiguous_historical_entries': len(snapshot_state.ambiguous_routes),
        'out_of_taxonomy_entries': len(snapshot_state.out_of_taxonomy_routes),
        'invalid_facet_entries': len(snapshot_state.invalid_facet_entries),
        'unresolved_routes': len(snapshot_state.unresolved_routes),
        'used_live_capabilities': used_live_capabilities,
        'unused_live_capabilities': len(accumulators) - used_live_capabilities,
        'entries_with_facets': snapshot_state.entries_with_facets,
        'facet_axes_declared': len(facet_registry),
        'facet_axes_used': sum(1 for axis in facet_axes if _dict_int(axis, 'entry_count') > 0),
        'families_declared': len(families),
        'families_used': sum(
            1 for item in family_coverage if _dict_int(item, 'used_capabilities') > 0
        ),
    }


def _signal_payload(signal: RoutingSignal) -> Dict[str, object]:
    """Convert one signal row to a JSON-friendly payload.

    Args:
        signal (RoutingSignal): Value for `signal`.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'capability': signal.capability,
        'family': signal.family,
        'owner_object': signal.owner_object,
        'primary_invariant': signal.primary_invariant,
        'routing_question': signal.routing_question,
        'decision_axes': list(signal.decision_axes),
        'active_count': signal.active_count,
        'archived_count': signal.archived_count,
        'total_count': signal.total_count,
        'non_direct_resolution_count': signal.non_direct_resolution_count,
        'legacy_via_normalized_count': signal.legacy_via_normalized_count,
        'alias_normalized_count': signal.alias_normalized_count,
        'historical_rule_normalized_count': signal.historical_rule_normalized_count,
        'last_seen_change': signal.last_seen_change,
        'last_seen_state': signal.last_seen_state,
        'last_seen_proposal_path': signal.last_seen_proposal_path,
    }


def _missing_change_entry(entry: ChangeRoutingEntry) -> Dict[str, object]:
    """Build one metadata-gap payload row.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'change_name': entry.change_name,
        'state': entry.state,
        'capability': entry.capability,
        'normalized_capability': entry.normalized_capability,
        'primary_invariant': entry.primary_invariant,
        'proposal_path': entry.proposal_path,
    }


def _unresolved_route_entry(entry: ChangeRoutingEntry) -> Dict[str, object]:
    """Build one unresolved-route payload row.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'category': entry.route_resolution or 'unknown_live_capability',
        'change_name': entry.change_name,
        'state': entry.state,
        'section': entry.section,
        'capability': entry.capability,
        'via': entry.via,
        'proposal_path': entry.proposal_path,
        'reason': entry.route_resolution_reason,
        'candidate_capabilities': list(entry.route_resolution_candidates),
    }


def _history_exception_entry(entry: ChangeRoutingEntry) -> Dict[str, object]:
    """Build one history-exception payload row.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'category': entry.route_resolution,
        'change_name': entry.change_name,
        'state': entry.state,
        'section': entry.section,
        'capability': entry.capability,
        'via': entry.via,
        'proposal_path': entry.proposal_path,
        'reason': entry.route_resolution_reason,
        'candidate_capabilities': list(entry.route_resolution_candidates),
    }


def _invalid_facet_entry(entry: ChangeRoutingEntry) -> Dict[str, object]:
    """Build one invalid-facet payload row.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'change_name': entry.change_name,
        'state': entry.state,
        'section': entry.section,
        'capability': entry.capability,
        'normalized_capability': entry.normalized_capability,
        'proposal_path': entry.proposal_path,
        'issues': list(entry.facet_issues),
    }


def _render_signal_table(signals: Sequence[Dict[str, object]]) -> List[str]:
    """Render the live-coverage table.

    Args:
        signals (Sequence[Dict[str, object]]): Value for `signals`.

    Returns:
        List[str]: Computed result.
    """
    lines = [
        '## Live Coverage',
        '',
        '| Capability | Family | Owner Object | Primary Invariant | Active | Archived | Total | Legacy-Via | Alias | Historical | Last Seen |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    for signal in signals:
        last_seen = _render_last_seen(signal)
        lines.append(
            '| `{0}` | `{1}` | `{2}` | {3} | {4} | {5} | {6} | {7} | {8} | {9} | {10} |'.format(
                str(signal.get('capability') or ''),
                _or_not_applicable(signal.get('family')),
                _or_not_applicable(signal.get('owner_object')),
                _or_not_applicable(signal.get('primary_invariant')),
                _dict_int(signal, 'active_count'),
                _dict_int(signal, 'archived_count'),
                _dict_int(signal, 'total_count'),
                _dict_int(signal, 'legacy_via_normalized_count'),
                _dict_int(signal, 'alias_normalized_count'),
                _dict_int(signal, 'historical_rule_normalized_count'),
                last_seen,
            )
        )
    return lines


def _render_routing_aids(signals: Sequence[Dict[str, object]]) -> List[str]:
    """Render decision-axis and routing-question hints for each capability.

    Args:
        signals (Sequence[Dict[str, object]]): Value for `signals`.

    Returns:
        List[str]: Computed result.
    """
    lines: List[str] = []
    for signal in signals:
        capability = str(signal.get('capability') or '')
        decision_axes = _as_string_list(signal.get('decision_axes'))
        axes_text = ', '.join(f'`{axis}`' for axis in decision_axes) or 'none'
        question = _or_not_applicable(signal.get('routing_question'))
        invariant = _or_not_applicable(signal.get('primary_invariant'))
        lines.append(
            f'- `{capability}`: axes={axes_text}; invariant={invariant}; question={question}'
        )
    return lines


def _render_family_coverage(rows: Sequence[Dict[str, object]]) -> List[str]:
    """Render family-coverage rows.

    Args:
        rows (Sequence[Dict[str, object]]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    if not rows:
        return ['No family coverage data was generated.']
    lines = [
        '| Family | Description | Live Capabilities | Used Capabilities | Total Entries |',
        '| --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        lines.append(
            '| `{0}` | {1} | {2} | {3} | {4} |'.format(
                str(row.get('family') or ''),
                _or_not_applicable(row.get('description')),
                _dict_int(row, 'live_capabilities'),
                _dict_int(row, 'used_capabilities'),
                _dict_int(row, 'total_entries'),
            )
        )
    return lines


def _render_facet_coverage(axes: Sequence[Dict[str, object]]) -> List[str]:
    """Render facet-coverage rows.

    Args:
        axes (Sequence[Dict[str, object]]): Value for `axes`.

    Returns:
        List[str]: Computed result.
    """
    if not axes or not any(_dict_int(axis, 'entry_count') > 0 for axis in axes):
        return ['No dynamic facet metadata was present in the scanned proposal history.']
    lines = [
        '| Axis | Value | Entries | Capabilities |',
        '| --- | --- | --- | --- |',
    ]
    for axis in axes:
        axis_name = str(axis.get('axis') or '')
        for value_row in _as_dict_list(axis.get('used_values')):
            capabilities = (
                ', '.join(
                    '`{0}`'.format(item) for item in _as_string_list(value_row.get('capabilities'))
                )
                or 'none'
            )
            lines.append(
                '| `{0}` | `{1}` | {2} | {3} |'.format(
                    axis_name,
                    str(value_row.get('value') or ''),
                    _dict_int(value_row, 'count'),
                    capabilities,
                )
            )
    return lines


def _render_metadata_gaps(rows: Sequence[Dict[str, object]]) -> List[str]:
    """Render metadata-gap bullets.

    Args:
        rows (Sequence[Dict[str, object]]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    if not rows:
        return ['No `change=` metadata gaps were found.']
    return [
        '- `{0}` in `{1}` ({2}) has no `change=` metadata.'.format(
            str(row.get('capability') or ''),
            str(row.get('change_name') or ''),
            str(row.get('state') or ''),
        )
        for row in rows
    ]


def _render_facet_issues(rows: Sequence[Dict[str, object]]) -> List[str]:
    """Render archived or active facet issues.

    Args:
        rows (Sequence[Dict[str, object]]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    if not rows:
        return ['No invalid facet metadata was recorded.']
    lines: List[str] = []
    for row in rows:
        issues = '; '.join(_as_string_list(row.get('issues'))) or 'unknown facet issue'
        lines.append(
            '- `{0}` in `{1}` ({2}) has facet issues: {3}'.format(
                str(row.get('capability') or ''),
                str(row.get('change_name') or ''),
                str(row.get('state') or ''),
                issues,
            )
        )
    return lines


def _render_unresolved_routes(rows: Sequence[Dict[str, object]]) -> List[str]:
    """Render unresolved-route bullets.

    Args:
        rows (Sequence[Dict[str, object]]): Value for `rows`.

    Returns:
        List[str]: Computed result.
    """
    if not rows:
        return ['No unresolved routes were found.']
    rendered: List[str] = []
    for row in rows:
        category = str(row.get('category') or 'unknown')
        reason = _optional_text(row.get('reason'))
        candidates = ', '.join(
            '`{0}`'.format(item) for item in _as_string_list(row.get('candidate_capabilities'))
        )
        suffix_parts = []
        if row.get('via'):
            suffix_parts.append('legacy `via=`: `{0}`'.format(str(row.get('via') or '')))
        if candidates:
            suffix_parts.append('candidates: {0}'.format(candidates))
        if reason:
            suffix_parts.append(reason)
        suffix = '; '.join(suffix_parts)
        if suffix:
            suffix = ' ({0})'.format(suffix)
        rendered.append(
            '- `{0}` in `{1}` ({2}) is classified as `{3}`{4}.'.format(
                str(row.get('capability') or ''),
                str(row.get('change_name') or ''),
                str(row.get('state') or ''),
                category,
                suffix,
            )
        )
    return rendered


def _render_topology_health(payload: Mapping[str, object]) -> List[str]:
    """Render objective topology-health bullets.

    Args:
        payload (Mapping[str, object]): Value for `payload`.

    Returns:
        List[str]: Computed result.
    """
    no_history = _as_string_list(payload.get('live_capabilities_without_history'))
    active_only = _as_dict_list(payload.get('active_only_capabilities'))
    legacy_heavy = _as_dict_list(payload.get('history_normalization_heavy_capabilities'))
    exception_counts = _as_dict(payload.get('history_exception_counts'))
    lines = [
        '- No-history live capabilities: {0}'.format(len(no_history)),
        '- Active-only live capabilities: {0}'.format(len(active_only)),
        '- History-normalization-heavy capabilities: {0}'.format(len(legacy_heavy)),
        '- History exceptions: ambiguous={0}, out-of-taxonomy={1}, unknown={2}, invalid-facets={3}'.format(
            _dict_int(exception_counts, 'ambiguous_historical_routes'),
            _dict_int(exception_counts, 'out_of_taxonomy_routes'),
            _dict_int(exception_counts, 'unknown_routes'),
            _dict_int(exception_counts, 'invalid_facet_entries'),
        ),
    ]
    if no_history:
        lines.append(
            '- No-history capabilities: {0}'.format(
                ', '.join('`{0}`'.format(item) for item in no_history)
            )
        )
    if active_only:
        lines.append(
            '- Active-only capabilities: {0}'.format(
                ', '.join('`{0}`'.format(str(item.get('capability') or '')) for item in active_only)
            )
        )
    if legacy_heavy:
        lines.append(
            '- History-normalization-heavy capabilities: {0}'.format(
                ', '.join(
                    '`{0}`'.format(str(item.get('capability') or '')) for item in legacy_heavy
                )
            )
        )
    return lines


def _render_last_seen(signal: Mapping[str, object]) -> str:
    """Render last-seen text for one signal row.

    Args:
        signal (Mapping[str, object]): Value for `signal`.

    Returns:
        str: Computed result.
    """
    state = _optional_text(signal.get('last_seen_state'))
    change_name = _optional_text(signal.get('last_seen_change'))
    if state is None or change_name is None:
        return 'none'
    return '{0}:{1}'.format(state, change_name)


def _optional_match_value(pattern: re.Pattern[str], text: str) -> Optional[str]:
    """Return one regex capture-group value, normalized to stripped text.

    Args:
        pattern (re.Pattern[str]): Value for `pattern`.
        text (str): Value for `text`.

    Returns:
        Optional[str]: Computed result.
    """
    match = pattern.search(str(text or ''))
    if match is None:
        return None
    value = str(match.group('value') or '').strip()
    return value or None


def _relative_posix_path(root: Path, path: Path) -> str:
    """Return path relative to root using POSIX separators.

    Args:
        root (Path): Value for `root`.
        path (Path): Value for `path`.

    Returns:
        str: Computed result.
    """
    return path.relative_to(root).as_posix()


def _optional_text(value: object) -> Optional[str]:
    """Return stripped text or `None` when blank.

    Args:
        value (object): Value for `value`.

    Returns:
        Optional[str]: Computed result.
    """
    text = str(value or '').strip()
    return text or None


def _tuple_text(value: object) -> Tuple[str, ...]:
    """Return one tuple containing only nonblank string items.

    Args:
        value (object): Value for `value`.

    Returns:
        Tuple[str, ...]: Computed result.
    """
    if not isinstance(value, (list, tuple)):
        return ()
    ordered: List[str] = []
    for item in value:
        text = str(item or '').strip()
        if text:
            ordered.append(text)
    return tuple(ordered)


def _dict_int(mapping: Mapping[str, object], key: str) -> int:
    """Return one integer value from a mapping, defaulting to zero.

    Args:
        mapping (Mapping[str, object]): Value for `mapping`.
        key (str): Value for `key`.

    Returns:
        int: Computed result.
    """
    value = mapping.get(key, 0)
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _as_dict(value: object) -> Dict[str, object]:
    """Return a dict value or an empty dict.

    Args:
        value (object): Value for `value`.

    Returns:
        Dict[str, object]: Computed result.
    """
    if isinstance(value, dict):
        return value
    return {}


def _as_dict_list(value: object) -> List[Dict[str, object]]:
    """Return a list containing only dict items.

    Args:
        value (object): Value for `value`.

    Returns:
        List[Dict[str, object]]: Computed result.
    """
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _as_string_list(value: object) -> List[str]:
    """Return a list containing only non-blank string items.

    Args:
        value (object): Value for `value`.

    Returns:
        List[str]: Computed result.
    """
    if not isinstance(value, list):
        return []
    result: List[str] = []
    for item in value:
        text = str(item or '').strip()
        if text:
            result.append(text)
    return result


def _is_later_entry(
    entry: ChangeRoutingEntry,
    accumulator: _RoutingAccumulator,
) -> bool:
    """Return whether one entry should replace current last-seen metadata.

    Args:
        entry (ChangeRoutingEntry): Value for `entry`.
        accumulator (_RoutingAccumulator): Value for `accumulator`.

    Returns:
        bool: Computed result.
    """
    current_state = accumulator.last_seen_state
    current_change = accumulator.last_seen_change
    if current_state is None or current_change is None:
        return True
    entry_rank = 1 if entry.state == ACTIVE_CHANGE_STATE else 0
    current_rank = 1 if current_state == ACTIVE_CHANGE_STATE else 0
    if entry_rank != current_rank:
        return entry_rank > current_rank
    return entry.change_name > current_change


def _or_not_applicable(value: object) -> str:
    """Return text or a stable placeholder when blank.

    Args:
        value (object): Value for `value`.

    Returns:
        str: Computed result.
    """
    text = str(value or '').strip()
    return text or 'n/a'
