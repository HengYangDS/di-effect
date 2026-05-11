"""Shared optional package catalog.

Responsibility: own the public package-fact interface used by package-local integration registries.
Usage: package registries bind catalog records to local dependency ids, extras, and capabilities.
Boundary: static package metadata only; no optional package imports or package-local capability facts.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional._catalog.packages import _PACKAGES
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor

# ============================================================================
# Public API
# ============================================================================


def ecosystem_package_ids() -> Tuple[str, ...]:
    """Return canonical external package ids."""
    return tuple(_PACKAGES)


def ecosystem_package_record(package: str) -> OptionalDependencyDescriptor:
    """Return one external package record."""
    package_key = normalize_non_empty_str(package, field='package')
    try:
        return _PACKAGES[package_key]
    except KeyError as exc:
        raise KeyError(package_key) from exc


def ecosystem_optional_dependency_descriptor(
    package: str,
    *,
    dependency_id: Optional[str] = None,
    import_path: Optional[str] = None,
    optional_extra: Optional[str] = None,
    requirement: Optional[str] = None,
    runtime_version_spec: Optional[str] = None,
    selection_rationale: Optional[str] = None,
) -> OptionalDependencyDescriptor:
    """Bind one external package record to a package-local optional dependency id."""
    record = ecosystem_package_record(package)
    return OptionalDependencyDescriptor(
        dependency_id=dependency_id or record.dependency_id,
        distribution=record.distribution,
        import_path=import_path or record.import_path,
        latest_supported_version=record.latest_supported_version,
        min_python=record.min_python,
        requirement=requirement or record.requirement,
        optional_extra=optional_extra,
        selection_rationale=selection_rationale or record.selection_rationale,
        runtime_version_spec=runtime_version_spec or record.runtime_version_spec,
    )


def ecosystem_requirement(package: str) -> str:
    """Return the requirement expression for one external package."""
    return ecosystem_package_record(package).requirement


def ecosystem_version_pin(package: str) -> str:
    """Return a strict version pin for runtime images that need reproducible installs."""
    record = ecosystem_package_record(package)
    return f'{record.distribution}=={record.latest_supported_version}'
