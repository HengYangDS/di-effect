"""Execution plan compilation (ADR-013)."""

from typing import Any
from typing import Optional
from typing import Tuple

import di_effect_compat.patches as attrs
from di_effect_core.computation import Computation
from di_effect_core.keys import DepKey
from di_effect_core.keys import normalize_dep_key
from di_effect_core.lazy import lazy_target
from di_effect_core.registry import Registration
from di_effect_core.registry import Registry
from di_effect_core.result.core import Result


@attrs.frozen
class _PlanDependency:
    name: str
    dep_type: Any
    requested_key: Optional[DepKey]
    dep_key: Optional[DepKey]
    reg: Optional[Registration]
    reg_version: Optional[int]
    is_lazy: bool = False


@attrs.frozen
class _DependencySnapshot:
    requested: DepKey
    resolved: DepKey
    version: Optional[int]


@attrs.frozen
class ExecutionPlan:
    """Compiled execution plan for a computation."""

    computation: Computation
    dependencies: Tuple[_PlanDependency, ...]
    precompiled: Tuple[Tuple[str, DepKey, Registration], ...]
    lazy: Tuple[Tuple[str, DepKey], ...]
    dynamic: Tuple[Tuple[str, Any], ...]
    dep_snapshot: Tuple[_DependencySnapshot, ...]
    registry_version: int
    graph_version: int

    def is_valid(self, registry: Registry) -> bool:
        for snapshot in self.dep_snapshot:
            current_key = registry.resolve_alias(snapshot.requested)
            if current_key != snapshot.resolved:
                return False
            if snapshot.version is None:
                continue
            reg = registry.get(current_key, resolve_alias=False)
            if reg is None or reg.version != snapshot.version:
                return False
        return True

    def run(self, injector: Any, overrides: dict) -> Result:
        resolve_precompiled = injector._resolve_precompiled
        resolve_dependency = injector._resolve_dependency
        make_lazy_resolver = injector._make_lazy

        if overrides:
            resolved = {}
            override_keys = overrides
            for name, dep_key, reg in self.precompiled:
                if name in override_keys:
                    continue
                resolved[name] = resolve_precompiled(dep_key, reg)
            for name, dep_key in self.lazy:
                if name in override_keys:
                    continue
                resolved[name] = make_lazy_resolver(dep_key)
            for name, dep_type in self.dynamic:
                if name in override_keys:
                    continue
                resolved[name] = resolve_dependency(dep_type)
            resolved.update(overrides)
            return self.computation.effect.run(resolved)

        resolved = {name: resolve_precompiled(dep_key, reg) for name, dep_key, reg in self.precompiled}
        if self.lazy:
            resolved.update({name: make_lazy_resolver(dep_key) for name, dep_key in self.lazy})
        if self.dynamic:
            resolved.update({name: resolve_dependency(dep_type) for name, dep_type in self.dynamic})
        return self.computation.effect.run(resolved)


def compile_execution_plan(
    computation: Computation,
    registry: Registry,
    registry_version: int,
    graph_version: int,
) -> ExecutionPlan:
    """Compile a computation into an execution plan."""
    dep_items = tuple(sorted(computation.dep.items(), key=lambda item: item[0]))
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

        if requested_key is not None and resolved_key is not None:
            if requested_key not in seen_snapshot:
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
        computation=computation,
        dependencies=tuple(dependencies),
        precompiled=tuple(precompiled),
        lazy=tuple(lazy),
        dynamic=tuple(dynamic),
        dep_snapshot=tuple(snapshots),
        registry_version=registry_version,
        graph_version=graph_version,
    )


__all__ = [
    'ExecutionPlan',
    'compile_execution_plan',
]
