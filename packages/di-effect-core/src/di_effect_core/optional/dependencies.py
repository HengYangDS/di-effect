"""Optional dependency descriptors.

Responsibility: define reusable optional dependency facts for package-local integration registries.
Usage: package owners build lazy optional probes from these descriptors instead of duplicating facts.
Boundary: descriptor helpers only; no package-specific registry state or import side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Iterable
from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.core import OptionalDependency
from di_effect_core.optional.core import optional

# ============================================================================
# Public API
# ============================================================================


@frozen
class OptionalDependencyDescriptor:
    """Static facts for one optional dependency integration."""

    dependency_id: str
    distribution: str
    import_path: str
    latest_supported_version: str
    min_python: str
    requirement: str
    optional_extra: Optional[str] = None
    selection_rationale: Optional[str] = None
    runtime_version_spec: Optional[str] = None


@frozen
class OptionalDependencyProbe:
    """Lazy optional dependency probe derived from one descriptor."""

    dependency_id: str
    distribution: str
    import_path: str
    optional_dependency: OptionalDependency


def build_optional_dependency_probe(descriptor: OptionalDependencyDescriptor) -> OptionalDependency:
    """Return a lazy optional dependency probe from one descriptor."""
    return optional(
        descriptor.distribution,
        optional_dependency_version_spec(descriptor),
        import_path=descriptor.import_path,
    )


def optional_dependency_version_spec(
    descriptor: OptionalDependencyDescriptor,
) -> Optional[str]:
    """Return the version specifier encoded in one optional requirement."""
    try:
        from packaging.requirements import Requirement
    except ModuleNotFoundError:
        return None
    if descriptor.runtime_version_spec:
        return descriptor.runtime_version_spec
    try:
        specifier = str(Requirement(descriptor.requirement).specifier)
    except (TypeError, ValueError):
        return None
    return specifier or None


def build_optional_dependency_probe_record(
    descriptor: OptionalDependencyDescriptor,
    *,
    dependency_id: Optional[str] = None,
) -> OptionalDependencyProbe:
    """Return canonical probe facts plus the lazy optional dependency handle."""
    return OptionalDependencyProbe(
        dependency_id=dependency_id or descriptor.dependency_id,
        distribution=descriptor.distribution,
        import_path=descriptor.import_path,
        optional_dependency=build_optional_dependency_probe(descriptor),
    )


def build_optional_dependency_probe_mapping(
    descriptors: Iterable[Tuple[str, OptionalDependencyDescriptor]],
) -> Mapping[str, OptionalDependencyProbe]:
    """Return canonical probe records keyed by domain-local dependency id."""
    return {
        dependency_id: build_optional_dependency_probe_record(
            descriptor,
            dependency_id=dependency_id,
        )
        for dependency_id, descriptor in descriptors
    }


def build_optional_dependency_probe_mapping_from_records(
    records: Iterable[object],
    *,
    package_attr: str = 'package',
    package_dependency_attr: Optional[str] = None,
    dependency_id_attr: str = 'dependency_id',
) -> Mapping[str, OptionalDependencyProbe]:
    """Return probe records from domain registry records that expose package facts."""
    probes = {}
    for record in records:
        package = getattr(record, package_attr)
        if package is None:
            continue
        if package_dependency_attr is not None:
            package = getattr(package, package_dependency_attr)
        dependency_id = str(getattr(record, dependency_id_attr))
        probes[dependency_id] = build_optional_dependency_probe_record(
            package,
            dependency_id=dependency_id,
        )
    return probes
