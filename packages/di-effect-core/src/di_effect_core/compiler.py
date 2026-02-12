"""Execution plan compilation (ADR-013)."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

import di_effect_compat.attrs as attrs
from di_effect_core.computation import Computation
from di_effect_core.keys import DepKey
from di_effect_core.keys import key_display
from di_effect_core.keys import key_id
from di_effect_core.keys import normalize_dep_key
from di_effect_core.lazy import lazy_target
from di_effect_core.registry import Registration
from di_effect_core.registry import Registry
from di_effect_core.result.core import Result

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
    """Compiled execution plan for a computation."""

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
        return json.dumps(self.to_dict(), indent=2, sort_keys=True)

    def _snapshot_mismatch_counts(self, registry: Registry) -> Tuple[int, int]:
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
            if current_version != snapshot.version:
                if len(registration_samples) < limit:
                    registration_samples.append(
                        {
                            'key': key_display(current_key),
                            'plan_version': snapshot.version,
                            'current_version': current_version,
                        }
                    )
        return alias_samples, registration_samples

    def is_valid(self, registry: Registry) -> bool:
        alias_mismatches, registration_mismatches = self._snapshot_mismatch_counts(registry)
        return alias_mismatches == 0 and registration_mismatches == 0

    def compatibility_report(
        self,
        registry: Registry,
        registry_version: int,
        graph_version: int,
    ) -> dict:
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
        if registry_version != self.registry_version:
            return False
        if graph_version != self.graph_version:
            return False
        return self.is_valid(registry)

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

        resolved = {
            name: resolve_precompiled(dep_key, reg)
            for name, dep_key, reg in self.precompiled
        }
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


def _computation_identity(computation: Computation) -> Dict[str, Optional[object]]:
    fn = getattr(computation, '_fn', computation)
    name = getattr(fn, '__name__', None)
    qualname = getattr(fn, '__qualname__', None) or name or type(fn).__name__
    module = getattr(fn, '__module__', None) or type(fn).__module__
    code = getattr(fn, '__code__', None)
    filename = getattr(code, 'co_filename', None) if code else None
    firstlineno = getattr(code, 'co_firstlineno', None) if code else None
    return {
        'module': module,
        'qualname': qualname,
        'name': name or qualname,
        'filename': filename,
        'firstlineno': firstlineno,
    }


def _dependency_identity(dep: _PlanDependency) -> Dict[str, Optional[object]]:
    return {
        'name': dep.name,
        'requested_key': key_id(dep.requested_key) if dep.requested_key is not None else None,
        'resolved_key': key_id(dep.dep_key) if dep.dep_key is not None else None,
        'registration_version': dep.reg_version,
        'is_lazy': dep.is_lazy,
    }


def _snapshot_identity(snapshot: _DependencySnapshot) -> Dict[str, Optional[object]]:
    return {
        'requested_key': key_id(snapshot.requested),
        'resolved_key': key_id(snapshot.resolved),
        'registration_version': snapshot.version,
    }


def _sorted_dependency_identities(
    dependencies: Tuple[_PlanDependency, ...],
) -> List[Dict[str, Optional[object]]]:
    return [_dependency_identity(dep) for dep in dependencies]


def _sorted_snapshot_identities(
    snapshots: Tuple[_DependencySnapshot, ...],
) -> List[Dict[str, Optional[object]]]:
    entries = [_snapshot_identity(snapshot) for snapshot in snapshots]
    return sorted(
        entries,
        key=lambda item: (
            item.get('requested_key') or '',
            item.get('resolved_key') or '',
        ),
    )


def _fingerprint_payload(
    computation: Computation,
    dependencies: Tuple[_PlanDependency, ...],
    dep_snapshot: Tuple[_DependencySnapshot, ...],
    registry_version: int,
    graph_version: int,
) -> Dict[str, object]:
    return {
        'schema_version': PLAN_SCHEMA_VERSION,
        'computation': _computation_identity(computation),
        'registry_version': registry_version,
        'graph_version': graph_version,
        'dependencies': _sorted_dependency_identities(dependencies),
        'snapshots': _sorted_snapshot_identities(dep_snapshot),
    }


def _plan_fingerprint(payload: Dict[str, object]) -> str:
    data = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf-8')).hexdigest()
