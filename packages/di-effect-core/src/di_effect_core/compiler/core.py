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

import attrs

from di_effect_core.computation.core import Computation
from di_effect_core.computation.marker_contracts import dependency_items
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_display
from di_effect_core.keys.identity import key_id
from di_effect_core.keys.normalize import normalize_dep_key
from di_effect_core.registry.core import Registry
from di_effect_core.registry.registration import Registration
from di_effect_core.registry.versions import RegistryVersion
from di_effect_core.runtime.fingerprints.content import digest_text
from di_effect_core.runtime.lazy import lazy_target

# ============================================================================
# Types and Constants
# ============================================================================

PLAN_SCHEMA_VERSION = 1

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class ExecutionPlan:
    """Compiled execution plan for a computation."""

    plan_id: str
    computation: Computation
    dependencies: tuple["_PlanDependency", ...]
    precompiled: tuple[tuple[str, DepKey, Registration], ...]
    lazy: tuple[tuple[str, DepKey], ...]
    dynamic: tuple[tuple[str, Any], ...]
    dep_snapshot: tuple["_DependencySnapshot", ...]
    registry_version: int
    graph_version: int

    def to_dict(self) -> dict:
        """Serialize the execution plan into a JSON-friendly mapping."""
        return {
            "schema_version": PLAN_SCHEMA_VERSION,
            "plan_id": self.plan_id,
            "computation": _computation_identity(self.computation),
            "registry_version": self.registry_version,
            "graph_version": self.graph_version,
            "dependencies": _sorted_dependency_identities(self.dependencies),
            "snapshots": _sorted_snapshot_identities(self.dep_snapshot),
            "counts": {
                "dependencies": len(self.dependencies),
                "precompiled": len(self.precompiled),
                "lazy": len(self.lazy),
                "dynamic": len(self.dynamic),
            },
        }

    def to_json(self) -> str:
        """Serialize the execution plan to formatted JSON."""
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def _snapshot_mismatch_counts(self, registry: Registry | RegistryVersion) -> tuple[int, int]:
        """Return snapshot mismatch counts."""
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
        registry: Registry | RegistryVersion,
        *,
        limit: int = 5,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Return snapshot mismatch samples."""
        if limit <= 0:
            return [], []
        alias_samples: list[dict[str, Any]] = []
        registration_samples: list[dict[str, Any]] = []
        for snapshot in self.dep_snapshot:
            current_key = registry.resolve_alias(snapshot.requested)
            if current_key != snapshot.resolved:
                if len(alias_samples) < limit:
                    alias_samples.append(
                        {
                            "requested": key_display(snapshot.requested),
                            "plan_resolved": key_display(snapshot.resolved),
                            "current_resolved": key_display(current_key),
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
                        "key": key_display(current_key),
                        "plan_version": snapshot.version,
                        "current_version": current_version,
                    }
                )
        return alias_samples, registration_samples

    def is_valid(self, registry: Registry | RegistryVersion) -> bool:
        """Return True when dependency snapshots still match the registry."""
        alias_mismatches, registration_mismatches = self._snapshot_mismatch_counts(registry)
        return alias_mismatches == 0 and registration_mismatches == 0

    def compatibility_report(
        self,
        registry: Registry | RegistryVersion,
        registry_version: int,
        graph_version: int,
    ) -> dict:
        """Build a compatibility report against current registry state."""
        alias_mismatches, registration_mismatches = self._snapshot_mismatch_counts(registry)
        alias_samples, registration_samples = self._snapshot_mismatch_samples(registry)
        return {
            "plan_id": self.plan_id,
            "plan_registry_version": self.registry_version,
            "plan_graph_version": self.graph_version,
            "current_registry_version": registry_version,
            "current_graph_version": graph_version,
            "alias_mismatch_count": alias_mismatches,
            "registration_mismatch_count": registration_mismatches,
            "mismatch_samples": {
                "alias": alias_samples,
                "registration": registration_samples,
            },
        }

    def is_compatible(
        self, registry: Registry | RegistryVersion, registry_version: int, graph_version: int
    ) -> bool:
        """Return True when plan versions and snapshots match current state."""
        if registry_version != self.registry_version:
            return False
        if graph_version != self.graph_version:
            return False
        return self.is_valid(registry)


def compile_execution_plan(
    computation: Computation,
    registry: Registry | RegistryVersion,
    registry_version: int,
    graph_version: int,
) -> ExecutionPlan:
    """Compile a computation into an execution plan."""
    # Order once per compilation; the plan cache (Executor layer) prevents
    # redundant compilations for the same computation + registry version.
    dep_items = dependency_items(computation.dep)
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


# ============================================================================
# Private Helpers
# ============================================================================


def _fingerprint_payload(
    computation: Computation,
    dependencies: tuple["_PlanDependency", ...],
    dep_snapshot: tuple["_DependencySnapshot", ...],
    registry_version: int,
    graph_version: int,
) -> dict[str, object]:
    """Build fingerprint payload."""
    return {
        "schema_version": PLAN_SCHEMA_VERSION,
        "computation": _computation_identity(computation),
        "registry_version": registry_version,
        "graph_version": graph_version,
        "dependencies": _sorted_dependency_identities(dependencies),
        "snapshots": _sorted_snapshot_identities(dep_snapshot),
    }


@attrs.frozen
class _PlanDependency:
    name: str
    dep_type: Any
    requested_key: DepKey | None
    dep_key: DepKey | None
    reg: Registration | None
    reg_version: int | None
    is_lazy: bool = False


@attrs.frozen
class _DependencySnapshot:
    requested: DepKey
    resolved: DepKey
    version: int | None


def _computation_identity(computation: Computation) -> dict[str, object | None]:
    """Return computation identity."""
    fn = getattr(computation, "_fn", computation)
    name = getattr(fn, "__name__", None)
    qualname = getattr(fn, "__qualname__", None) or name or type(fn).__name__
    module = getattr(fn, "__module__", None) or type(fn).__module__
    code = getattr(fn, "__code__", None)
    filename = getattr(code, "co_filename", None) if code else None
    firstlineno = getattr(code, "co_firstlineno", None) if code else None
    return {
        "module": module,
        "qualname": qualname,
        "name": name or qualname,
        "filename": filename,
        "firstlineno": firstlineno,
    }


def _dependency_identity(dep: _PlanDependency) -> dict[str, object | None]:
    """Return dependency identity."""
    return {
        "name": dep.name,
        "requested_key": key_id(dep.requested_key) if dep.requested_key is not None else None,
        "resolved_key": key_id(dep.dep_key) if dep.dep_key is not None else None,
        "registration_version": dep.reg_version,
        "is_lazy": dep.is_lazy,
    }


def _snapshot_identity(snapshot: _DependencySnapshot) -> dict[str, object | None]:
    """Return snapshot identity."""
    return {
        "requested_key": key_id(snapshot.requested),
        "resolved_key": key_id(snapshot.resolved),
        "registration_version": snapshot.version,
    }


def _sorted_dependency_identities(
    dependencies: tuple[_PlanDependency, ...],
) -> list[dict[str, object | None]]:
    """Return dependency identities in plan order."""
    return [_dependency_identity(dep) for dep in dependencies]


def _sorted_snapshot_identities(
    snapshots: tuple[_DependencySnapshot, ...],
) -> list[dict[str, object | None]]:
    """Return snapshot identities sorted by requested and resolved key."""
    entries = [_snapshot_identity(snapshot) for snapshot in snapshots]
    return sorted(
        entries,
        key=lambda item: (
            item.get("requested_key") or "",
            item.get("resolved_key") or "",
        ),
    )


def _plan_fingerprint(payload: dict[str, object]) -> str:
    """Return a deterministic plan fingerprint for a JSON-safe payload."""
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return digest_text(data)
