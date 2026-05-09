"""Package metadata topology comparison helpers.

Responsibility: compare tracked package names against the topology policy and canonical package role rules.
Usage: import from the metadata consistency package only.
Boundary: topology mismatch detection only; canonical project metadata comparison lives elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Dict
from typing import List
from typing import Set

from di_effect_tooling.repo.package.policy.topology.loading import PackageTopologyPolicy

# ============================================================================
# Public API
# ============================================================================


def topology_metadata_mismatches(
    packages: Dict[str, Path],
    topology_policy: PackageTopologyPolicy,
) -> List[str]:
    """Return package topology mismatches against tracked package records."""
    mismatches: List[str] = []
    actual_names = set(packages.keys())
    topology_by_name = topology_policy.by_name
    topology_names = set(topology_by_name)
    canonical_package = topology_policy.canonical_package

    _append_topology_presence_mismatches(mismatches, actual_names, topology_names)
    _append_canonical_package_mismatches(
        mismatches,
        topology_policy=topology_policy,
        canonical_package=canonical_package,
    )
    _append_fold_target_mismatches(mismatches, topology_policy=topology_policy)
    return mismatches


# ============================================================================
# Private Helpers
# ============================================================================


def _append_topology_presence_mismatches(
    mismatches: List[str],
    actual_names: Set[str],
    topology_names: Set[str],
) -> None:
    for name in sorted(actual_names - topology_names):
        mismatches.append(f'{name}: missing package topology row')
    for name in sorted(topology_names - actual_names):
        mismatches.append(f'{name}: package topology row exists but package is missing')


def _append_canonical_package_mismatches(
    mismatches: List[str],
    *,
    topology_policy: PackageTopologyPolicy,
    canonical_package: str,
) -> None:
    topology_by_name = topology_policy.by_name
    canonical_row = topology_by_name.get(canonical_package)
    if canonical_row is not None and canonical_row.disposition != 'keep':
        mismatches.append(f'Canonical package {canonical_package!r} must have disposition "keep".')
    if canonical_row is not None and canonical_row.track != 'shared':
        mismatches.append(f'Canonical package {canonical_package!r} must have track "shared".')
    if canonical_row is not None and canonical_row.role != 'kernel':
        mismatches.append(f'Canonical package {canonical_package!r} must have role "kernel".')


def _append_fold_target_mismatches(
    mismatches: List[str],
    *,
    topology_policy: PackageTopologyPolicy,
) -> None:
    topology_by_name = topology_policy.by_name
    for name in sorted(topology_by_name):
        row = topology_by_name[name]
        if row.disposition != 'fold':
            continue
        target = row.target
        if not target:
            mismatches.append(f'{name}: fold target is required')
            continue
        target_row = topology_by_name.get(target)
        if target_row is None:
            mismatches.append(f'{name}: fold target {target!r} not found')
            continue
        if target_row.disposition != 'keep':
            mismatches.append(f'{name}: fold target {target!r} must have disposition "keep"')
