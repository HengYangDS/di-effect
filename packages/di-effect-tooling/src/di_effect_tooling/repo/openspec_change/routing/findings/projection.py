"""OpenSpec routing finding projection owner.

Responsibility: project routing entries into canonical diagnostic and governance finding batches.
Usage: import from routing surface builders, completeness checks, governance reporting, and focused tests.
Boundary: one semantic owner for routing-finding projection; routing entry reading and finding models stay external.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.findings.model import (
    OPENSPEC_ROUTING_FINDING_ERROR,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import (
    OPENSPEC_ROUTING_FINDING_FACET,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import (
    OPENSPEC_ROUTING_FINDING_GOVERNANCE,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import (
    OPENSPEC_ROUTING_FINDING_RESOLUTION,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import (
    OPENSPEC_ROUTING_FINDING_WARNING,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.surface.changed import ACTIVE_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.surface.changed import ARCHIVED_CHANGE_STATE

# ============================================================================
# Public API
# ============================================================================


def routing_diagnostic_findings_for_entry(
    entry: ChangeRoutingEntry,
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return normalized routing diagnostics for one routing entry."""
    findings = []
    findings.extend(_resolution_findings(entry))
    findings.extend(_facet_findings(entry))
    return tuple(findings)


def routing_governance_findings_for_entry(
    entry: ChangeRoutingEntry,
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return governance findings for one routing entry."""
    if entry.state != ACTIVE_CHANGE_STATE:
        return ()

    findings = []

    if entry.section == NEW_CAPABILITIES_SECTION and entry.reuse == 'reuse':
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='new_capability_declares_reuse',
                message=(
                    f'proposal marks new capability `{entry.capability}` with contradictory `reuse=reuse`; '
                    'route pure reuse through Modified Capabilities or declare an extracting/new owner'
                ),
            )
        )
    if entry.section == MODIFIED_CAPABILITIES_SECTION and entry.reuse == 'new':
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='modified_capability_declares_new',
                message=(
                    f'proposal marks modified capability `{entry.capability}` with contradictory `reuse=new`; '
                    'new owner creation belongs in New Capabilities'
                ),
            )
        )

    if entry.section == NEW_CAPABILITIES_SECTION:
        if entry.normalized_capability is None:
            return tuple(findings)
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='existing_capability_marked_new',
                message=f'proposal marks existing capability `{entry.capability}` as new',
            )
        )
        return tuple(findings)

    if entry.section != MODIFIED_CAPABILITIES_SECTION:
        return tuple(findings)

    if entry.normalized_capability is None:
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='unknown_capability_marked_modified',
                message=f'proposal marks unknown capability `{entry.capability}` as modified',
            )
        )
    return tuple(findings)


def subject_owner_findings(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return same-change subject-owner split findings for active routing entries."""
    findings = []
    for subject, grouped in _active_subject_groups(entries).items():
        change_names = {entry.change_name for entry in grouped}
        owner_tokens = _owner_tokens(grouped)
        if len(change_names) != 1 or len(owner_tokens) <= 1:
            continue
        ordered = sorted(grouped, key=lambda item: (item.proposal_path, item.capability))
        entry = ordered[0]
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='subject_split_across_capabilities',
                message=(
                    'subject `{}` routes to multiple capability owners in active change `{}`: {}; '
                    'one subject must resolve to one owner surface'.format(
                        subject,
                        entry.change_name,
                        ', '.join(f'`{owner}`' for owner in owner_tokens),
                    )
                ),
            )
        )
    return tuple(findings)


def subject_overlap_findings(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return cross-change active subject overlap findings."""
    findings = []
    for subject, grouped in _active_subject_groups(entries).items():
        change_names = sorted({entry.change_name for entry in grouped})
        if len(change_names) <= 1:
            continue
        ordered = sorted(grouped, key=lambda item: (item.proposal_path, item.capability))
        entry = ordered[0]
        change_owner_pairs = []
        seen_pairs = set()
        for item in ordered:
            pair = (item.change_name, _owner_token(item))
            if pair in seen_pairs:
                continue
            seen_pairs.add(pair)
            change_owner_pairs.append(pair)
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='subject_reused_across_active_changes',
                message=(
                    'subject `{}` appears in multiple active changes: {}; '
                    'merge the work or split the subject boundary before implementation'.format(
                        subject,
                        ', '.join(
                            f'`{change_name}` -> `{owner}`'
                            for change_name, owner in change_owner_pairs
                        ),
                    )
                ),
            )
        )
    return tuple(findings)


def routing_findings_for_entries(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return normalized routing findings for routing entries."""
    findings = []
    for entry in entries:
        findings.extend(routing_diagnostic_findings_for_entry(entry))
    return tuple(findings)


def routing_governance_findings_for_entries(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return active-route governance findings for routing entries."""
    findings = []
    for entry in entries:
        findings.extend(routing_governance_findings_for_entry(entry))
    findings.extend(subject_owner_findings(entries))
    return tuple(findings)


def routing_workspace_governance_findings_for_entries(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return workspace-scope governance findings for active routing entries."""
    return tuple(subject_overlap_findings(entries))


# ============================================================================
# Private Helpers
# ============================================================================


def _finding(
    entry: ChangeRoutingEntry,
    *,
    severity: str,
    category: str,
    code: str,
    message: str,
) -> OpenSpecRoutingFinding:
    return OpenSpecRoutingFinding(
        proposal_path=entry.proposal_path,
        change_name=entry.change_name,
        state=entry.state,
        capability=entry.capability,
        normalized_capability=entry.normalized_capability or '',
        severity=severity,
        category=category,
        code=code,
        message=message,
    )


def _active_error_or_warning(entry: ChangeRoutingEntry) -> str:
    if entry.state == ACTIVE_CHANGE_STATE:
        return OPENSPEC_ROUTING_FINDING_ERROR
    if entry.state == ARCHIVED_CHANGE_STATE:
        return OPENSPEC_ROUTING_FINDING_WARNING
    return OPENSPEC_ROUTING_FINDING_WARNING


def _normalized_capability_text(entry: ChangeRoutingEntry) -> str:
    return entry.normalized_capability or '<unresolved>'


def _facet_findings(entry: ChangeRoutingEntry) -> Tuple[OpenSpecRoutingFinding, ...]:
    findings = []
    for issue in entry.facet_issues:
        findings.append(
            _finding(
                entry,
                severity=_active_error_or_warning(entry),
                category=OPENSPEC_ROUTING_FINDING_FACET,
                code='invalid_dynamic_facet_metadata',
                message=f'capability `{entry.capability}` has invalid dynamic facet metadata: {issue}',
            )
        )
    return tuple(findings)


def _resolution_findings(entry: ChangeRoutingEntry) -> Tuple[OpenSpecRoutingFinding, ...]:
    if entry.route_resolution == 'unknown':
        return (
            _finding(
                entry,
                severity=_active_error_or_warning(entry),
                category=OPENSPEC_ROUTING_FINDING_RESOLUTION,
                code='unknown_route',
                message=_unknown_route_message(entry),
            ),
        )
    return ()


def _unknown_route_message(entry: ChangeRoutingEntry) -> str:
    return f'capability `{entry.capability}` does not resolve to a live capability'


def _active_subject_groups(
    entries: Sequence[ChangeRoutingEntry],
) -> Dict[str, Tuple[ChangeRoutingEntry, ...]]:
    grouped = {}
    for entry in entries:
        if entry.state != ACTIVE_CHANGE_STATE:
            continue
        subject = str(entry.subject or '').strip()
        if not subject:
            continue
        grouped.setdefault(subject, []).append(entry)
    return {subject: tuple(items) for subject, items in grouped.items()}


def _owner_tokens(entries: Sequence[ChangeRoutingEntry]) -> Tuple[str, ...]:
    owners = sorted({_owner_token(entry) for entry in entries})
    return tuple(owners)


def _owner_token(entry: ChangeRoutingEntry) -> str:
    normalized = str(entry.normalized_capability or '').strip()
    if normalized:
        return normalized
    return entry.capability
