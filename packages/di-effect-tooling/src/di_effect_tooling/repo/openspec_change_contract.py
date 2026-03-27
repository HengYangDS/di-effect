"""Shared OpenSpec change-folder contract helpers.

Responsibility: Read tracked active-change folder facts into one SSOT contract object.
Usage: Import from OpenSpec validation, reporting, and maintenance helpers.
Boundary: Local filesystem inspection plus proposal/tasks contract readers only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Tuple

from di_effect_compat.attrs import field
from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_proposal_contract import ProposalCapabilityContract
from di_effect_tooling.repo.openspec_proposal_contract import read_proposal_capability_contract
from di_effect_tooling.repo.openspec_proposal_metadata import MODIFIED_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_proposal_metadata import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_tasks_status import OpenSpecTasksStatus
from di_effect_tooling.repo.openspec_tasks_status import read_openspec_tasks_status

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeContract',
    'REQUIRED_ACTIVE_CHANGE_ARTIFACTS',
    'read_openspec_change_contract',
]

# ============================================================================
# Types and Constants
# ============================================================================

REQUIRED_ACTIVE_CHANGE_ARTIFACTS = ('.openspec.yaml', 'proposal.md', 'tasks.md')
_MIN_DELTA_SPEC_DEPTH = 2


@frozen
class OpenSpecChangeContract:
    """Aggregated tracked facts for one active OpenSpec change folder.

    Attributes:
        folder (Path): Change folder path.
        proposal_contract (ProposalCapabilityContract): Parsed proposal capability contract.
        tasks_status (OpenSpecTasksStatus): Parsed tasks status metadata.
        required_artifacts (Tuple[str, ...]): Canonical required artifact names.
        existing_artifacts (Dict[str, bool]): Presence map for required artifacts.
        delta_spec_paths (Tuple[Path, ...]): Canonical delta spec paths under `specs/<capability>/spec.md`.
        delta_capabilities (Tuple[str, ...]): Capability names inferred from canonical delta spec paths.
    """

    folder: Path
    proposal_contract: ProposalCapabilityContract
    tasks_status: OpenSpecTasksStatus
    required_artifacts: Tuple[str, ...] = REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    existing_artifacts: Dict[str, bool] = field(factory=dict)
    delta_spec_paths: Tuple[Path, ...] = ()
    delta_capabilities: Tuple[str, ...] = ()

    @property
    def missing_required_artifacts(self) -> Tuple[str, ...]:
        """Return required artifacts not present in the change folder.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return tuple(
            artifact
            for artifact in self.required_artifacts
            if not self.existing_artifacts.get(artifact, False)
        )

    @property
    def has_delta_specs(self) -> bool:
        """Return whether the change publishes at least one canonical delta spec.

        Returns:
            bool: Computed result.
        """
        return bool(self.delta_spec_paths)

    @property
    def new_capabilities(self) -> Tuple[str, ...]:
        """Return declared new capabilities from proposal contract.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return self.proposal_contract.section_capabilities[NEW_CAPABILITIES_SECTION]

    @property
    def modified_capabilities(self) -> Tuple[str, ...]:
        """Return declared modified capabilities from proposal contract.

        Returns:
            Tuple[str, ...]: Computed result.
        """
        return self.proposal_contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION]


# ============================================================================
# Public API
# ============================================================================


def read_openspec_change_contract(folder: Path) -> OpenSpecChangeContract:
    """Read one active change folder into a shared contract object.

    Args:
        folder (Path): Value for `folder`.

    Returns:
        OpenSpecChangeContract: Computed result.
    """
    required_artifacts = REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    existing_artifacts = {artifact: (folder / artifact).exists() for artifact in required_artifacts}
    delta_spec_paths, delta_capabilities = _delta_spec_inventory(folder)
    return OpenSpecChangeContract(
        folder=folder,
        required_artifacts=required_artifacts,
        existing_artifacts=existing_artifacts,
        delta_spec_paths=delta_spec_paths,
        delta_capabilities=delta_capabilities,
        proposal_contract=read_proposal_capability_contract(folder / 'proposal.md'),
        tasks_status=read_openspec_tasks_status(folder / 'tasks.md'),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _delta_spec_inventory(folder: Path) -> Tuple[Tuple[Path, ...], Tuple[str, ...]]:
    """Return canonical delta spec paths and capability names for one change.

    Args:
        folder (Path): Value for `folder`.

    Returns:
        Tuple[Tuple[Path, ...], Tuple[str, ...]]: Computed result.
    """
    specs_root = folder / 'specs'
    if not specs_root.is_dir():
        return (), ()
    paths: List[Path] = []
    capabilities: List[str] = []
    for path in sorted(specs_root.rglob('spec.md')):
        try:
            rel = path.relative_to(specs_root)
        except ValueError:
            continue
        if len(rel.parts) < _MIN_DELTA_SPEC_DEPTH:
            continue
        paths.append(path)
        capability = rel.parts[0]
        if capability not in capabilities:
            capabilities.append(capability)
    return tuple(paths), tuple(capabilities)
