"""Execution plan compiler for dependency graphs.

Responsibility: Compile dependency graphs into executable plans so execution stays repeatable.
Usage: Use within injector planning and compilation flows.
Boundary: No execution or resolution.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_core.compiler._shared import _computation_identity
from di_effect_core.compiler._shared import _DependencySnapshot
from di_effect_core.compiler._shared import _plan_fingerprint
from di_effect_core.compiler._shared import _PlanDependency
from di_effect_core.compiler._shared import _sorted_dependency_identities
from di_effect_core.compiler._shared import _sorted_snapshot_identities
from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.registry import Registry
from di_effect_core.runtime.lazy import lazy_target

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'ExecutionPlan',
    'PLAN_SCHEMA_VERSION',
    'compile_execution_plan',
]

# ============================================================================
# Types and Constants
# ============================================================================

PLAN_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ExecutionPlan:
    """Compiled execution plan for a computation.

    Attributes:
        plan_id (str): Stored plan id.
        computation (Computation): Stored computation.
        dependencies (Tuple['_PlanDependency', ...]): Stored dependencies.
        precompiled (Tuple[Tuple[str, DepKey, Registration], ...]): Stored precompiled.
        lazy (Tuple[Tuple[str, DepKey], ...]): Stored lazy.
        dynamic (Tuple[Tuple[str, Any], ...]): Stored dynamic.
        dep_snapshot (Tuple['_DependencySnapshot', ...]): Stored dep snapshot.
        registry_version (int): Stored registry version.
        graph_version (int): Stored graph version.

    Notes:
        Fields are grouped by concern: identity (plan_id, computation),
        resolution buckets (dependencies, precompiled, lazy, dynamic),
        snapshot data (dep_snapshot), and version guards (registry_version,
        graph_version).  Merging the three resolution buckets into a single
        tagged sequence would reduce field count but lose O(1) bucket access.
    """

    plan_id: str
    computation: Computation
    dependencies: Tuple['_PlanDependency', ...]
    precompiled: Tuple[Tuple[str, DepKey, Registration], ...]
    lazy: Tuple[Tuple[str, DepKey], ...]
    dynamic: Tuple[Tuple[str, Any], ...]
    dep_snapshot: Tuple['_DependencySnapshot', ...]
    registry_version: int
    graph_version: int

    def to_dict(self) -> dict:
        """Serialize the execution plan into a JSON-friendly mapping.

        Returns:
            dict: Dictionary with plan metadata, dependency snapshots, and counts.
        """
        return {
            'schema_version': PLAN_SCHEMA_VERSION,
            'plan_id': self.plan_id,
            'computation': _computation_identity(self.computation),
            'registry_version': self.registry_version,
            'graph_version': self.graph_version,
            'dependencies': _sorted_dependency_identities(self.dependencies),
            'snapshots': _sorted_snapshot_identities(self.dep_snapshot),
            'counts': {
                'dependencies': len(self.dependencies),
                'precompiled': len(self.precompiled),
                'lazy': len(self.lazy),
                'dynamic': len(self.dynamic),
            },
        }

    def to_json(self) -> str:
        """Serialize the execution plan to formatted JSON.

        Returns:
            str: JSON string representation of the plan metadata.
        """
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def _snapshot_mismatch_counts(self, registry: Registry) -> Tuple[int, int]:
        """Return snapshot mismatch counts.

        Args:
            registry (Registry): Input registry.

        Returns:
            Tuple[int, int]: Computed result.
        """
        alias_mismatches = 0
        registration_mismatches = 0
        for snapshot in self.dep_snapshot:
            current_key = registry.resolve_alias(snapshot.requested)
            if current_key != snapshot.resolved:
                alias_mismatches += 1
                continue
            if snapshot.version is None:
                continue
            reg = registry.get(current_key, resolve_alias=False)
            if reg is None or reg.version != snapshot.version:
                registration_mismatches += 1
        return alias_mismatches, registration_mismatches

    def _snapshot_mismatch_samples(
        self,
        registry: Registry,
        *,
        limit: int = 5,
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Return snapshot mismatch samples.

        Args:
            registry (Registry): Input registry.
            limit (int): Input limit.

        Returns:
            Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]: Computed result.
        """
        if limit <= 0:
            return [], []
        alias_samples: List[Dict[str, Any]] = []
        registration_samples: List[Dict[str, Any]] = []
        for snapshot in self.dep_snapshot:
            current_key = registry.resolve_alias(snapshot.requested)
            if current_key != snapshot.resolved:
                if len(alias_samples) < limit:
                    alias_samples.append(
                        {
                            'requested': key_display(snapshot.requested),
                            'plan_resolved': key_display(snapshot.resolved),
                            'current_resolved': key_display(current_key),
                        }
                    )
                continue
            if snapshot.version is None:
                continue
            reg = registry.get(current_key, resolve_alias=False)
            current_version = reg.version if reg is not None else None
            if current_version != snapshot.version and len(registration_samples) < limit:
                registration_samples.append(
                    {
                        'key': key_display(current_key),
                        'plan_version': snapshot.version,
                        'current_version': current_version,
                    }
                )
        return alias_samples, registration_samples

    def is_valid(self, registry: Registry) -> bool:
        """Return True when dependency snapshots still match the registry.

        Args:
            registry (Registry): Registry to compare against stored snapshots.

        Returns:
            bool: True when alias and registration snapshots match current registry.
        """
        alias_mismatches, registration_mismatches = self._snapshot_mismatch_counts(registry)
        return alias_mismatches == 0 and registration_mismatches == 0

    def compatibility_report(
        self,
        registry: Registry,
        registry_version: int,
        graph_version: int,
    ) -> dict:
        """Build a compatibility report against current registry state.

        Args:
            registry (Registry): Registry to compare against stored snapshots.
            registry_version (int): Current registry version.
            graph_version (int): Current dependency graph version.

        Returns:
            dict: Dictionary with mismatch counts and sample discrepancies.
        """
        alias_mismatches, registration_mismatches = self._snapshot_mismatch_counts(registry)
        alias_samples, registration_samples = self._snapshot_mismatch_samples(registry)
        return {
            'plan_id': self.plan_id,
            'plan_registry_version': self.registry_version,
            'plan_graph_version': self.graph_version,
            'current_registry_version': registry_version,
            'current_graph_version': graph_version,
            'alias_mismatch_count': alias_mismatches,
            'registration_mismatch_count': registration_mismatches,
            'mismatch_samples': {
                'alias': alias_samples,
                'registration': registration_samples,
            },
        }

    def is_compatible(self, registry: Registry, registry_version: int, graph_version: int) -> bool:
        """Return True when plan versions and snapshots match current state.

        Args:
            registry (Registry): Registry to compare against stored snapshots.
            registry_version (int): Current registry version.
            graph_version (int): Current dependency graph version.

        Returns:
            bool: True when registry versions match and snapshots are still valid.
        """
        if registry_version != self.registry_version:
            return False
        if graph_version != self.graph_version:
            return False
        return self.is_valid(registry)


def compile_execution_plan(
    computation: Computation,
    registry: Registry,
    registry_version: int,
    graph_version: int,
) -> ExecutionPlan:
    """Compile a computation into an execution plan.

    Args:
        computation (Computation): Computation to compile.
        registry (Registry): Registry used to resolve dependencies.
        registry_version (int): Current registry version.
        graph_version (int): Current graph version.

    Returns:
        ExecutionPlan: ExecutionPlan with dependency snapshots and metadata.
    """
    # Sort once per compilation; the plan cache (Executor layer) prevents
    # redundant compilations for the same computation + registry version.
    dep_items = tuple(sorted(computation.dep.items(), key=lambda item: str(item[0])))
    dependencies = []
    precompiled = []
    lazy = []
    dynamic = []
    snapshots = []
    seen_snapshot = set()
    for name, dep_type in dep_items:
        lazy_dep = lazy_target(dep_type)
        dep_target = lazy_dep or dep_type
        requested_key = None
        resolved_key = None
        reg = None
        try:
            requested_key = normalize_dep_key(dep_target)
            resolved_key = registry.resolve_alias(requested_key)
            reg = registry.get(resolved_key, resolve_alias=False)
        except TypeError:
            requested_key = None

        if (
            requested_key is not None
            and resolved_key is not None
            and requested_key not in seen_snapshot
        ):
            snapshots.append(
                _DependencySnapshot(
                    requested=requested_key,
                    resolved=resolved_key,
                    version=reg.version if reg is not None else None,
                )
            )
            seen_snapshot.add(requested_key)

        if lazy_dep is not None and resolved_key is not None:
            dependencies.append(
                _PlanDependency(
                    name=name,
                    dep_type=dep_type,
                    requested_key=requested_key,
                    dep_key=resolved_key,
                    reg=reg,
                    reg_version=reg.version if reg is not None else None,
                    is_lazy=True,
                )
            )
            lazy.append((name, resolved_key))
            continue

        if resolved_key is None:
            dependencies.append(
                _PlanDependency(
                    name=name,
                    dep_type=dep_type,
                    requested_key=None,
                    dep_key=None,
                    reg=None,
                    reg_version=None,
                    is_lazy=False,
                )
            )
            dynamic.append((name, dep_type))
            continue

        if reg is None:
            dependencies.append(
                _PlanDependency(
                    name=name,
                    dep_type=dep_type,
                    requested_key=requested_key,
                    dep_key=None,
                    reg=None,
                    reg_version=None,
                    is_lazy=False,
                )
            )
            dynamic.append((name, dep_type))
        else:
            dependencies.append(
                _PlanDependency(
                    name=name,
                    dep_type=dep_type,
                    requested_key=requested_key,
                    dep_key=resolved_key,
                    reg=reg,
                    reg_version=reg.version,
                    is_lazy=False,
                )
            )
            precompiled.append((name, resolved_key, reg))

    return ExecutionPlan(
        plan_id=_plan_fingerprint(
            _fingerprint_payload(
                computation,
                tuple(dependencies),
                tuple(snapshots),
                registry_version,
                graph_version,
            )
        ),
        computation=computation,
        dependencies=tuple(dependencies),
        precompiled=tuple(precompiled),
        lazy=tuple(lazy),
        dynamic=tuple(dynamic),
        dep_snapshot=tuple(snapshots),
        registry_version=registry_version,
        graph_version=graph_version,
    )


def _fingerprint_payload(
    computation: Computation,
    dependencies: Tuple[_PlanDependency, ...],
    dep_snapshot: Tuple[_DependencySnapshot, ...],
    registry_version: int,
    graph_version: int,
) -> Dict[str, object]:
    """Build fingerprint payload.

    Args:
        computation (Computation): Input computation.
        dependencies (Tuple[_PlanDependency, ...]): Input dependencies.
        dep_snapshot (Tuple[_DependencySnapshot, ...]): Input dep snapshot.
        registry_version (int): Input registry version.
        graph_version (int): Input graph version.

    Returns:
        Dict[str, object]: Computed result.
    """
    return {
        'schema_version': PLAN_SCHEMA_VERSION,
        'computation': _computation_identity(computation),
        'registry_version': registry_version,
        'graph_version': graph_version,
        'dependencies': _sorted_dependency_identities(dependencies),
        'snapshots': _sorted_snapshot_identities(dep_snapshot),
    }
