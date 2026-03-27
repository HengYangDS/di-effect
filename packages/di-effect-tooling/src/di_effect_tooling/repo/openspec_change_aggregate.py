"""Shared OpenSpec active-change aggregate helpers.

Responsibility: Expose single-change OpenSpec aggregate views over the canonical change surface.
Usage: Import from OpenSpec checks, reporting, and maintenance flows that need one change view.
Boundary: Local filesystem inspection only through the shared change surface aggregate.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change_audit import OpenSpecChangeAudit
from di_effect_tooling.repo.openspec_change_contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
from di_effect_tooling.repo.openspec_change_surface_aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_change_surface_aggregate import read_change_surface_aggregate
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec_path_audit import OpenSpecSpecPathAudit

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeAggregate',
    'read_active_change_aggregate',
    'read_active_change_aggregates',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangeAggregate:
    """Aggregated active OpenSpec change view.

    Attributes:
        surface_aggregate (OpenSpecChangeSurfaceAggregate): Canonical single-change surface.
    """

    surface_aggregate: OpenSpecChangeSurfaceAggregate

    @property
    def contract(self) -> OpenSpecChangeContract:
        """Return the shared change-folder contract.

        Returns:
            OpenSpecChangeContract: Computed result.
        """
        return self.surface_aggregate.contract

    @property
    def audit(self) -> OpenSpecChangeAudit:
        """Return a compatibility audit view over the same surface.

        Returns:
            OpenSpecChangeAudit: Computed result.
        """
        return OpenSpecChangeAudit(surface_aggregate=self.surface_aggregate)

    @property
    def folder(self) -> Path:
        """Return the active change folder path.

        Returns:
            Path: Computed result.
        """
        return self.surface_aggregate.folder

    @property
    def relative_folder(self) -> str:
        """Return the slash-normalized active change folder path.

        Returns:
            str: Computed result.
        """
        return self.surface_aggregate.relative_folder

    @property
    def findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return completeness findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.findings

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required-scaffold findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.required_findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal consistency findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.proposal_findings

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks status findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.tasks_findings

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.advisory_findings

    @property
    def delta_spec_audits(self) -> Tuple[OpenSpecSpecPathAudit, ...]:
        """Return owned delta-spec audits for the change.

        Returns:
            Tuple[OpenSpecSpecPathAudit, ...]: Computed result.
        """
        return self.surface_aggregate.delta_spec_audits

    @property
    def delta_spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened delta-spec findings owned by the change.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        return self.surface_aggregate.delta_spec_findings

    @property
    def routing_surface(self) -> OpenSpecChangeRoutingSurface:
        """Return routed proposal surface owned by the change.

        Returns:
            OpenSpecChangeRoutingSurface: Computed result.
        """
        return self.surface_aggregate.routing_surface

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return routed proposal entries owned by the change.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Computed result.
        """
        return self.surface_aggregate.routing_entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return gate-grade routing governance findings for the change.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.surface_aggregate.routing_governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return typed routing findings derived from the change's routing entries.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.surface_aggregate.routing_findings

    @property
    def errors(self) -> Tuple[str, ...]:
        """Return blocking finding lines for compatibility callers.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return self.surface_aggregate.errors

    @property
    def warnings(self) -> Tuple[str, ...]:
        """Return advisory finding lines for compatibility callers.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return self.surface_aggregate.warnings


# ============================================================================
# Public API
# ============================================================================


def read_active_change_aggregate(folder: Path) -> OpenSpecChangeAggregate:
    """Return one aggregate for an active OpenSpec change folder.

    Args:
        folder (Path): Active change folder path.

    Returns:
        OpenSpecChangeAggregate: Computed result.
    """
    return OpenSpecChangeAggregate(surface_aggregate=read_change_surface_aggregate(folder))


def read_active_change_aggregates(root: Path) -> Tuple[OpenSpecChangeAggregate, ...]:
    """Return aggregates for all active OpenSpec change folders.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[OpenSpecChangeAggregate, ...]: Computed result.
    """
    return tuple(read_active_change_aggregate(folder) for folder in active_change_dirs(root))
