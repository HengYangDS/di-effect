"""Shared OpenSpec routing finding types and render helpers.

Responsibility: Model normalized routing findings derived from proposal capability routing entries.
Usage: Import from OpenSpec routing aggregates, diagnostics, and policy-reporting surfaces.
Boundary: Pure value modeling and deterministic entry-to-finding projection only.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Sequence
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.surface import ACTIVE_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.surface import ARCHIVED_CHANGE_STATE
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OPENSPEC_ROUTING_FINDING_ERROR',
    'OPENSPEC_ROUTING_FINDING_WARNING',
    'OPENSPEC_ROUTING_FINDING_RESOLUTION',
    'OPENSPEC_ROUTING_FINDING_NORMALIZATION',
    'OPENSPEC_ROUTING_FINDING_FACET',
    'OPENSPEC_ROUTING_FINDING_GOVERNANCE',
    'OpenSpecRoutingFinding',
    'render_routing_findings',
    'routing_governance_findings_for_entries',
    'routing_findings_for_entries',
]

# ============================================================================
# Types and Constants
# ============================================================================

OPENSPEC_ROUTING_FINDING_ERROR = 'error'
OPENSPEC_ROUTING_FINDING_WARNING = 'warning'

OPENSPEC_ROUTING_FINDING_RESOLUTION = 'resolution'
OPENSPEC_ROUTING_FINDING_NORMALIZATION = 'normalization'
OPENSPEC_ROUTING_FINDING_FACET = 'facet'
OPENSPEC_ROUTING_FINDING_GOVERNANCE = 'governance'


@frozen
class OpenSpecRoutingFinding:
    """One normalized routing finding derived from proposal routing metadata.

    Attributes:
        proposal_path (str): Repo-relative proposal path that owns the routing entry.
        change_name (str): Change folder name that owns the routing entry.
        state (str): Change state for the entry (`active` or `archived`).
        capability (str): Raw capability token from the proposal bullet.
        normalized_capability (str): Normalized live capability when available, else empty string.
        severity (str): Finding severity (`error` or `warning`).
        category (str): Stable routing bucket (`resolution`, `normalization`, or `facet`).
        code (str): Stable machine-oriented finding code.
        message (str): Human-oriented finding detail without path prefix.
    """

    proposal_path: str
    change_name: str
    state: str
    capability: str
    normalized_capability: str
    severity: str
    category: str
    code: str
    message: str

    @property
    def is_blocking(self) -> bool:
        """Return whether this routing finding is blocking.

        Returns:
            bool: True when the severity is `error`.
        """
        return self.severity == OPENSPEC_ROUTING_FINDING_ERROR

    @property
    def text(self) -> str:
        """Return one stable human-oriented finding line.

        Returns:
            str: Rendered `path: message` text.
        """
        return '{0}: {1}'.format(self.proposal_path, self.message)


# ============================================================================
# Public API
# ============================================================================


def routing_findings_for_entries(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return normalized routing findings for routing entries.

    Args:
        entries (Sequence[ChangeRoutingEntry]): Routing entries to project.

    Returns:
        Tuple[OpenSpecRoutingFinding, ...]: Stable ordered findings derived from the entries.
    """
    findings = []
    for entry in entries:
        findings.extend(_route_resolution_findings(entry))
        findings.extend(_normalization_findings(entry))
        findings.extend(_facet_findings(entry))
    return tuple(findings)


def routing_governance_findings_for_entries(
    entries: Sequence[ChangeRoutingEntry],
) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return active-route governance findings for routing entries.

    Args:
        entries (Sequence[ChangeRoutingEntry]): Routing entries to project.

    Returns:
        Tuple[OpenSpecRoutingFinding, ...]: Stable ordered governance findings.
    """
    findings = []
    for entry in entries:
        findings.extend(_governance_findings(entry))
    return tuple(findings)


def render_routing_findings(
    findings: Sequence[OpenSpecRoutingFinding],
) -> Tuple[str, ...]:
    """Return stable text lines for routing findings.

    Args:
        findings (Sequence[OpenSpecRoutingFinding]): Findings to render.

    Returns:
        Tuple[str, ...]: Rendered finding lines.
    """
    return tuple(finding.text for finding in findings)


# ============================================================================
# Private Helpers
# ============================================================================


def _route_resolution_findings(entry: ChangeRoutingEntry) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return route-resolution findings for one routing entry.

    Args:
        entry (ChangeRoutingEntry): Routing entry to evaluate.

    Returns:
        Tuple[OpenSpecRoutingFinding, ...]: Route-resolution findings.
    """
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
    if entry.route_resolution == 'ambiguous-historical':
        return (
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_WARNING,
                category=OPENSPEC_ROUTING_FINDING_RESOLUTION,
                code='ambiguous_historical_route',
                message=_ambiguous_historical_route_message(entry),
            ),
        )
    if entry.route_resolution == 'out-of-taxonomy':
        return (
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_WARNING,
                category=OPENSPEC_ROUTING_FINDING_RESOLUTION,
                code='out_of_taxonomy_route',
                message=_out_of_taxonomy_route_message(entry),
            ),
        )
    return ()


def _normalization_findings(entry: ChangeRoutingEntry) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return normalization findings for one routing entry.

    Args:
        entry (ChangeRoutingEntry): Routing entry to evaluate.

    Returns:
        Tuple[OpenSpecRoutingFinding, ...]: Normalization findings.
    """
    findings = []
    if entry.alias_normalized:
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_WARNING,
                category=OPENSPEC_ROUTING_FINDING_NORMALIZATION,
                code='alias_normalized',
                message='capability `{0}` normalizes to live capability `{1}` through declared alias'.format(
                    entry.capability,
                    _normalized_capability_text(entry),
                ),
            )
        )
    if entry.legacy_via_normalized:
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_WARNING,
                category=OPENSPEC_ROUTING_FINDING_NORMALIZATION,
                code='legacy_via_normalized',
                message='capability `{0}` routes to live capability `{1}` through legacy `via={2}` metadata'.format(
                    entry.capability,
                    _normalized_capability_text(entry),
                    entry.via or '',
                ),
            )
        )
    if entry.historical_rule_normalized:
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_WARNING,
                category=OPENSPEC_ROUTING_FINDING_NORMALIZATION,
                code='historical_rule_normalized',
                message='historical capability `{0}` normalizes to live capability `{1}` through tracked history rules'.format(
                    entry.capability,
                    _normalized_capability_text(entry),
                ),
            )
        )
    return tuple(findings)


def _facet_findings(entry: ChangeRoutingEntry) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return facet findings for one routing entry.

    Args:
        entry (ChangeRoutingEntry): Routing entry to evaluate.

    Returns:
        Tuple[OpenSpecRoutingFinding, ...]: Facet findings.
    """
    findings = []
    if entry.historical_facet_normalized:
        findings.append(
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_WARNING,
                category=OPENSPEC_ROUTING_FINDING_FACET,
                code='historical_facet_normalized',
                message='historical facet metadata was normalized for capability `{0}`'.format(
                    entry.capability
                ),
            )
        )
    for issue in entry.facet_issues:
        findings.append(
            _finding(
                entry,
                severity=_active_error_or_warning(entry),
                category=OPENSPEC_ROUTING_FINDING_FACET,
                code='invalid_dynamic_facet_metadata',
                message='capability `{0}` has invalid dynamic facet metadata: {1}'.format(
                    entry.capability,
                    issue,
                ),
            )
        )
    return tuple(findings)


def _governance_findings(entry: ChangeRoutingEntry) -> Tuple[OpenSpecRoutingFinding, ...]:
    """Return governance findings for one routing entry.

    Args:
        entry (ChangeRoutingEntry): Routing entry to evaluate.

    Returns:
        Tuple[OpenSpecRoutingFinding, ...]: Governance findings for active entries only.
    """
    if entry.state != ACTIVE_CHANGE_STATE:
        return ()

    if entry.section == NEW_CAPABILITIES_SECTION:
        if entry.normalized_capability is None:
            return ()
        if entry.alias_normalized:
            return (
                _finding(
                    entry,
                    severity=OPENSPEC_ROUTING_FINDING_ERROR,
                    category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                    code='existing_capability_alias_marked_new',
                    message=(
                        'proposal marks alias `{0}` for existing live capability `{1}` as new'.format(
                            entry.capability,
                            _normalized_capability_text(entry),
                        )
                    ),
                ),
            )
        return (
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='existing_capability_marked_new',
                message='proposal marks existing capability `{0}` as new'.format(entry.capability),
            ),
        )

    if entry.section != MODIFIED_CAPABILITIES_SECTION:
        return ()

    if entry.alias_normalized:
        return (
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='modified_capability_uses_alias',
                message=(
                    'proposal modifies live capability `{0}` through alias `{1}`; '
                    'route active changes directly by live capability name'.format(
                        _normalized_capability_text(entry),
                        entry.capability,
                    )
                ),
            ),
        )
    if entry.normalized_capability is None:
        return (
            _finding(
                entry,
                severity=OPENSPEC_ROUTING_FINDING_ERROR,
                category=OPENSPEC_ROUTING_FINDING_GOVERNANCE,
                code='unknown_capability_marked_modified',
                message='proposal marks unknown capability `{0}` as modified'.format(
                    entry.capability
                ),
            ),
        )
    return ()


def _finding(
    entry: ChangeRoutingEntry,
    *,
    severity: str,
    category: str,
    code: str,
    message: str,
) -> OpenSpecRoutingFinding:
    """Return one routing finding value for a routing entry.

    Args:
        entry (ChangeRoutingEntry): Routing entry to project.
        severity (str): Finding severity.
        category (str): Finding category.
        code (str): Stable finding code.
        message (str): Human-oriented finding detail.

    Returns:
        OpenSpecRoutingFinding: Projected routing finding.
    """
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


def _unknown_route_message(entry: ChangeRoutingEntry) -> str:
    """Return one message for an unresolved route.

    Args:
        entry (ChangeRoutingEntry): Routing entry to describe.

    Returns:
        str: Human-oriented unresolved-route message.
    """
    if entry.via:
        message = 'capability `{0}` with legacy `via={1}` metadata does not resolve to a live capability'.format(
            entry.capability,
            entry.via,
        )
    else:
        message = 'capability `{0}` does not resolve to a live capability'.format(entry.capability)
    if entry.route_resolution_reason:
        return '{0}; {1}'.format(message, entry.route_resolution_reason)
    return message


def _ambiguous_historical_route_message(entry: ChangeRoutingEntry) -> str:
    """Return one message for an ambiguous historical route.

    Args:
        entry (ChangeRoutingEntry): Routing entry to describe.

    Returns:
        str: Human-oriented ambiguous-route message.
    """
    candidates = ', '.join(
        '`{0}`'.format(candidate) for candidate in entry.route_resolution_candidates
    )
    message = 'historical capability `{0}` maps ambiguously to {1}'.format(
        entry.capability,
        candidates or 'multiple live capabilities',
    )
    if entry.route_resolution_reason:
        return '{0}; {1}'.format(message, entry.route_resolution_reason)
    return message


def _out_of_taxonomy_route_message(entry: ChangeRoutingEntry) -> str:
    """Return one message for an out-of-taxonomy historical route.

    Args:
        entry (ChangeRoutingEntry): Routing entry to describe.

    Returns:
        str: Human-oriented out-of-taxonomy message.
    """
    message = 'historical capability `{0}` is out of the current live taxonomy'.format(
        entry.capability
    )
    if entry.route_resolution_reason:
        return '{0}; {1}'.format(message, entry.route_resolution_reason)
    return message


def _active_error_or_warning(entry: ChangeRoutingEntry) -> str:
    """Return blocking severity for active entries and warning for archived entries.

    Args:
        entry (ChangeRoutingEntry): Routing entry to inspect.

    Returns:
        str: `error` for active entries, else `warning`.
    """
    if entry.state == ACTIVE_CHANGE_STATE:
        return OPENSPEC_ROUTING_FINDING_ERROR
    if entry.state == ARCHIVED_CHANGE_STATE:
        return OPENSPEC_ROUTING_FINDING_WARNING
    return OPENSPEC_ROUTING_FINDING_WARNING


def _normalized_capability_text(entry: ChangeRoutingEntry) -> str:
    """Return one normalized capability label for human-oriented messages.

    Args:
        entry (ChangeRoutingEntry): Routing entry to inspect.

    Returns:
        str: Normalized capability text or a fallback token.
    """
    return entry.normalized_capability or '<unresolved>'
