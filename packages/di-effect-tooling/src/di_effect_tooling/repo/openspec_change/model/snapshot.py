"""OpenSpec change snapshot owner.

Responsibility: define, inventory, and read one active OpenSpec change snapshot.
Usage: import from change-surface aggregates, completeness checks, changed-surface consumers, and
owner-focused tests.
Boundary: one semantic owner for single-change snapshot state and local filesystem inventory;
proposal-contract and tasks-status reading stay in their external owners.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityContract,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.reading import (
    read_proposal_capability_contract,
)
from di_effect_tooling.repo.openspec_change.model.tasks_status import OpenSpecTasksStatus
from di_effect_tooling.repo.openspec_change.model.tasks_status import read_openspec_tasks_status

# ============================================================================
# Types and Constants
# ============================================================================

_MIN_DELTA_SPEC_DEPTH = 2
REQUIRED_ACTIVE_CHANGE_ARTIFACTS = ('.openspec.yaml', 'proposal.md', 'tasks.md')

# ============================================================================
# Public API
# ============================================================================


def collect_required_artifact_presence(
    folder: Path,
    artifacts: Sequence[str],
) -> Dict[str, bool]:
    """Return required-artifact presence for one active change folder."""
    return {artifact: (folder / artifact).exists() for artifact in artifacts}


def read_delta_spec_inventory(folder: Path) -> Tuple[Tuple[Path, ...], Tuple[str, ...]]:
    """Return canonical delta spec paths and capability names for one change."""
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


@frozen
class OpenSpecChangeSnapshot:
    """Aggregated tracked facts for one active OpenSpec change folder."""

    folder: Path
    proposal_contract: ProposalCapabilityContract
    tasks_status: OpenSpecTasksStatus
    required_artifacts: Tuple[str, ...] = REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    existing_artifacts: Dict[str, bool] = field(factory=dict)
    delta_spec_paths: Tuple[Path, ...] = ()
    delta_capabilities: Tuple[str, ...] = ()

    @property
    def missing_required_artifacts(self) -> Tuple[str, ...]:
        """Return required artifacts not present in the change folder."""
        return tuple(
            artifact
            for artifact in self.required_artifacts
            if not self.existing_artifacts.get(artifact, False)
        )

    @property
    def has_delta_specs(self) -> bool:
        """Return whether the change publishes at least one canonical delta spec."""
        return bool(self.delta_spec_paths)

    @property
    def new_capabilities(self) -> Tuple[str, ...]:
        """Return declared new capabilities from proposal contract."""
        return self.proposal_contract.section_capabilities[NEW_CAPABILITIES_SECTION]

    @property
    def modified_capabilities(self) -> Tuple[str, ...]:
        """Return declared modified capabilities from proposal contract."""
        return self.proposal_contract.section_capabilities[MODIFIED_CAPABILITIES_SECTION]


def read_openspec_change_snapshot(folder: Path) -> OpenSpecChangeSnapshot:
    """Read one active change folder into a shared snapshot object."""
    required_artifacts = REQUIRED_ACTIVE_CHANGE_ARTIFACTS
    delta_spec_paths, delta_capabilities = read_delta_spec_inventory(folder)
    return OpenSpecChangeSnapshot(
        folder=folder,
        required_artifacts=required_artifacts,
        existing_artifacts=collect_required_artifact_presence(folder, required_artifacts),
        delta_spec_paths=delta_spec_paths,
        delta_capabilities=delta_capabilities,
        proposal_contract=read_proposal_capability_contract(folder / 'proposal.md'),
        tasks_status=read_openspec_tasks_status(folder / 'tasks.md'),
    )
