"""Shared OpenSpec change-folder audit helpers.

Responsibility: Expose single-change OpenSpec audit views over the canonical change surface.
Usage: Import from repo-local checks, maintenance flows, and reporting helpers.
Boundary: Local filesystem inspection only through the shared change surface aggregate.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change.contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change.contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change.findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change.findings import render_change_findings
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing_surface import OpenSpecChangeRoutingSurface
from di_effect_tooling.repo.openspec_change.surface import active_change_dirs
from di_effect_tooling.repo.openspec_change.surface_aggregate import OpenSpecChangeSurfaceAggregate
from di_effect_tooling.repo.openspec_change.surface_aggregate import build_change_surface_aggregate
from di_effect_tooling.repo.openspec_change.surface_aggregate import read_change_surface_aggregate
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeAudit',
    'audit_active_change_folders',
    'audit_openspec_change_contract',
    'audit_openspec_change_folder',
    'audit_required_change_scaffold',
    'audit_required_change_scaffold_findings',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangeAudit:
    """Audit result for one active OpenSpec change folder.

    Attributes:
        surface_aggregate (OpenSpecChangeSurfaceAggregate): Canonical single-change surface.
    """

    surface_aggregate: OpenSpecChangeSurfaceAggregate

    @property
    def folder(self) -> Path:
        """Return the active change folder path.

        Returns:
            Path: Computed result.
        """
        return self.surface_aggregate.folder

    @property
    def contract(self) -> OpenSpecChangeContract:
        """Return the shared change-folder contract.

        Returns:
            OpenSpecChangeContract: Computed result.
        """
        return self.surface_aggregate.contract

    @property
    def routing_surface(self) -> OpenSpecChangeRoutingSurface:
        """Return the routed proposal surface for the change.

        Returns:
            OpenSpecChangeRoutingSurface: Computed result.
        """
        return self.surface_aggregate.routing_surface

    @property
    def findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return audit findings in stable order.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.findings

    @property
    def relative_folder(self) -> str:
        """Return the slash-normalized folder path for this audit.

        Returns:
            str: Computed result.
        """
        return self.surface_aggregate.relative_folder

    @property
    def error_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return blocking findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.error_findings

    @property
    def warning_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.warning_findings

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required-scaffold findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.required_findings

    @property
    def routing_entries(self) -> Tuple[ChangeRoutingEntry, ...]:
        """Return routed proposal entries for this change.

        Returns:
            Tuple[ChangeRoutingEntry, ...]: Computed result.
        """
        return self.surface_aggregate.routing_entries

    @property
    def routing_governance_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return gate-grade routing governance findings for this change.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.surface_aggregate.routing_governance_findings

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return typed routing diagnostics for this change.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return self.surface_aggregate.routing_findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal/delta consistency findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.proposal_findings

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks status findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.tasks_findings

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for this change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.surface_aggregate.advisory_findings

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


def audit_active_change_folders(root: Path) -> Tuple[OpenSpecChangeAudit, ...]:
    """Return audit results for all active change folders.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[OpenSpecChangeAudit, ...]: Audit results ordered by folder path.
    """
    return tuple(audit_openspec_change_folder(folder) for folder in active_change_dirs(root))


def audit_required_change_scaffold(folder: Path) -> Tuple[str, ...]:
    """Return required scaffold issues for one active change folder.

    Args:
        folder (Path): Active change folder path.

    Returns:
        Tuple[str, ...]: Missing required artifact and delta-spec findings.
    """
    return render_change_findings(audit_required_change_scaffold_findings(folder))


def audit_required_change_scaffold_findings(folder: Path) -> Tuple[OpenSpecChangeFinding, ...]:
    """Return required scaffold findings for one active change folder.

    Args:
        folder (Path): Active change folder path.

    Returns:
        Tuple[OpenSpecChangeFinding, ...]: Missing required artifact and delta-spec findings.
    """
    contract = read_openspec_change_contract(folder)
    return build_change_surface_aggregate(
        contract,
        routing_surface=OpenSpecChangeRoutingSurface(),
    ).required_findings


def audit_openspec_change_contract(
    contract: OpenSpecChangeContract,
    *,
    routing_surface: Optional[OpenSpecChangeRoutingSurface] = None,
    routing_entries: Optional[Tuple[ChangeRoutingEntry, ...]] = None,
) -> OpenSpecChangeAudit:
    """Audit one shared change contract against repo-local OpenSpec governance.

    Args:
        contract (OpenSpecChangeContract): Shared change-folder contract.
        routing_surface (Optional[OpenSpecChangeRoutingSurface]): Optional preloaded routing
            surface for the same change contract.
        routing_entries (Optional[Tuple[ChangeRoutingEntry, ...]]): Optional preloaded routing
            entries for the same change contract.

    Returns:
        OpenSpecChangeAudit: Audit result for the contract.
    """
    return OpenSpecChangeAudit(
        surface_aggregate=build_change_surface_aggregate(
            contract,
            routing_surface=routing_surface,
            routing_entries=routing_entries,
        )
    )


def audit_openspec_change_folder(folder: Path) -> OpenSpecChangeAudit:
    """Audit one active change folder against repo-local OpenSpec governance.

    Args:
        folder (Path): Active change folder path.

    Returns:
        OpenSpecChangeAudit: Audit result for the folder.
    """
    return OpenSpecChangeAudit(surface_aggregate=read_change_surface_aggregate(folder))
