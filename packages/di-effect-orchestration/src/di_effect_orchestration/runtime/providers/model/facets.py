"""Provider package and image facets.

Responsibility: define immutable package and container-image facets for orchestration providers.
Usage: import from provider descriptor and registry modules.
Boundary: value models only; no registry state or provider SDK imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProviderPackage:
    """Python package facet for one orchestration provider."""

    dependency: OptionalDependencyDescriptor
    runtime_packages: Tuple[str, ...] = field(factory=tuple)

    @property
    def distribution(self) -> str:
        """Return the external distribution name."""
        return self.dependency.distribution

    @property
    def import_path(self) -> str:
        """Return the import path used for lazy provider probing."""
        return self.dependency.import_path

    @property
    def latest_supported_version(self) -> str:
        """Return the latest-supported provider package version."""
        return self.dependency.latest_supported_version

    @property
    def min_python(self) -> str:
        """Return the minimum supported Python version for the provider package."""
        return self.dependency.min_python

    @property
    def requirement(self) -> str:
        """Return the provider package requirement string."""
        return self.dependency.requirement


@frozen
class ProviderImage:
    """Container image facet for one orchestration provider."""

    repository: str
    tag: str

    @property
    def reference(self) -> str:
        """Return the full image reference."""
        return f'{self.repository}:{self.tag}'
