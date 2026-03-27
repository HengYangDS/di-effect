"""Shared OpenSpec active-change aggregate helpers.

Responsibility: Combine active change contract facts and completeness audit into one SSOT object.
Usage: Import from OpenSpec checks, reporting, and maintenance flows that need one change view.
Boundary: Local filesystem inspection only through contract and audit readers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change_audit import OpenSpecChangeAudit
from di_effect_tooling.repo.openspec_change_audit import audit_openspec_change_contract
from di_effect_tooling.repo.openspec_change_contract import OpenSpecChangeContract
from di_effect_tooling.repo.openspec_change_contract import read_openspec_change_contract
from di_effect_tooling.repo.openspec_change_findings import OpenSpecChangeFinding
from di_effect_tooling.repo.openspec_change_findings import relative_change_folder
from di_effect_tooling.repo.openspec_change_routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change_routing import read_change_routing_entries_for_folder
from di_effect_tooling.repo.openspec_change_surface import active_change_dirs
from di_effect_tooling.repo.openspec_change_surface import infer_repo_root_from_change_dir
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_routing_findings import routing_findings_for_entries
from di_effect_tooling.repo.openspec_spec_findings import OpenSpecSpecFinding
from di_effect_tooling.repo.openspec_spec_path_audit import OpenSpecSpecPathAudit
from di_effect_tooling.repo.openspec_spec_path_audit import audit_openspec_markdown_path
from di_effect_tooling.repo.paths.strings import normalize_slash_path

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
        contract (OpenSpecChangeContract): Shared change-folder contract.
        audit (OpenSpecChangeAudit): Completeness audit over the same contract.
        delta_spec_audits (Tuple[OpenSpecSpecPathAudit, ...]): Owned delta spec audits for the change.
        routing_entries (Tuple[ChangeRoutingEntry, ...]): Routed proposal entries owned by the change.
    """

    contract: OpenSpecChangeContract
    audit: OpenSpecChangeAudit
    delta_spec_audits: Tuple[OpenSpecSpecPathAudit, ...] = ()
    routing_entries: Tuple[ChangeRoutingEntry, ...] = ()

    @property
    def folder(self) -> Path:
        """Return the active change folder path.

        Returns:
            Path: Computed result.
        """
        return self.contract.folder

    @property
    def relative_folder(self) -> str:
        """Return the slash-normalized active change folder path.

        Returns:
            str: Computed result.
        """
        return self.audit.relative_folder

    @property
    def findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return completeness findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.audit.findings

    @property
    def required_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return required-scaffold findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.audit.required_findings

    @property
    def proposal_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return proposal consistency findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.audit.proposal_findings

    @property
    def tasks_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return tasks status findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.audit.tasks_findings

    @property
    def advisory_findings(self) -> Tuple[OpenSpecChangeFinding, ...]:
        """Return advisory findings for the change.

        Returns:
            Tuple[OpenSpecChangeFinding, ...]: Computed result.
        """
        return self.audit.advisory_findings

    @property
    def delta_spec_findings(self) -> Tuple[OpenSpecSpecFinding, ...]:
        """Return flattened delta spec findings owned by the change.

        Returns:
            Tuple[OpenSpecSpecFinding, ...]: Computed result.
        """
        findings = []
        for audit in self.delta_spec_audits:
            findings.extend(audit.findings)
        return tuple(findings)

    @property
    def routing_findings(self) -> Tuple[OpenSpecRoutingFinding, ...]:
        """Return typed routing findings derived from the change's routing entries.

        Returns:
            Tuple[OpenSpecRoutingFinding, ...]: Computed result.
        """
        return routing_findings_for_entries(self.routing_entries)

    @property
    def errors(self) -> Tuple[str, ...]:
        """Return blocking finding lines for compatibility callers.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return self.audit.errors

    @property
    def warnings(self) -> Tuple[str, ...]:
        """Return advisory finding lines for compatibility callers.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return self.audit.warnings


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
    contract = read_openspec_change_contract(folder)
    root = infer_repo_root_from_change_dir(folder)
    return OpenSpecChangeAggregate(
        contract=contract,
        audit=audit_openspec_change_contract(contract),
        delta_spec_audits=tuple(
            audit_openspec_markdown_path(root, _relative_path_under_folder(folder, path))
            for path in contract.delta_spec_paths
        ),
        routing_entries=read_change_routing_entries_for_folder(
            root,
            folder,
        ),
    )


def read_active_change_aggregates(root: Path) -> Tuple[OpenSpecChangeAggregate, ...]:
    """Return aggregates for all active OpenSpec change folders.

    Args:
        root (Path): Repository root.

    Returns:
        Tuple[OpenSpecChangeAggregate, ...]: Computed result.
    """
    return tuple(read_active_change_aggregate(folder) for folder in active_change_dirs(root))


# ============================================================================
# Private Helpers
# ============================================================================


def _relative_path_under_folder(folder: Path, path: Path) -> str:
    """Return one repo-relative slash-normalized child path under an active change folder.

    Args:
        folder (Path): Active change folder path.
        path (Path): Child path under the change folder.

    Returns:
        str: Repo-relative slash-normalized path.
    """
    return '{0}/{1}'.format(
        relative_change_folder(folder),
        normalize_slash_path(str(path.relative_to(folder))),
    )
