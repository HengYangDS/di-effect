"""Shared helpers for execution plan compilation.

Responsibility: Provide compiler-private models and identity helpers so execution stays repeatable.
Usage: Internal to di_effect_core.compiler.
Boundary: No public API; not for external use.
"""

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

from di_effect_compat import attrs
from di_effect_core.computation.core import Computation
from di_effect_core.keys.core import DepKey
from di_effect_core.keys.identity import key_id
from di_effect_core.registry.registration import Registration

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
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


# ============================================================================
# Private Helpers
# ============================================================================


def _computation_identity(computation: Computation) -> Dict[str, Optional[object]]:
    """Internal helper for computation identity."""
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
    """Internal helper for dependency identity."""
    return {
        'name': dep.name,
        'requested_key': key_id(dep.requested_key) if dep.requested_key is not None else None,
        'resolved_key': key_id(dep.dep_key) if dep.dep_key is not None else None,
        'registration_version': dep.reg_version,
        'is_lazy': dep.is_lazy,
    }


def _snapshot_identity(snapshot: _DependencySnapshot) -> Dict[str, Optional[object]]:
    """Internal helper for snapshot identity."""
    return {
        'requested_key': key_id(snapshot.requested),
        'resolved_key': key_id(snapshot.resolved),
        'registration_version': snapshot.version,
    }


def _sorted_dependency_identities(
    dependencies: Tuple[_PlanDependency, ...],
) -> List[Dict[str, Optional[object]]]:
    """Return sorted dependency identities."""
    return [_dependency_identity(dep) for dep in dependencies]


def _sorted_snapshot_identities(
    snapshots: Tuple[_DependencySnapshot, ...],
) -> List[Dict[str, Optional[object]]]:
    """Return sorted snapshot identities."""
    entries = [_snapshot_identity(snapshot) for snapshot in snapshots]
    return sorted(
        entries,
        key=lambda item: (
            item.get('requested_key') or '',
            item.get('resolved_key') or '',
        ),
    )


def _plan_fingerprint(payload: Dict[str, object]) -> str:
    """Internal helper for plan fingerprint."""
    data = json.dumps(payload, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(data.encode('utf-8')).hexdigest()
