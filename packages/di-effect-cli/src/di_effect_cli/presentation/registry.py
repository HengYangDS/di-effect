"""Canonical CLI presentation dependency registry.

Responsibility: hold optional terminal presentation package facts shared by CLI helpers.
Usage: import from console helpers, dependency probes, and drift tests.
Boundary: static dependency metadata only; no rich, tqdm, or terminal side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

DEPENDENCY_RICH = 'rich'
DEPENDENCY_TQDM = 'tqdm'

# ============================================================================
# Public API
# ============================================================================


@frozen
class PresentationDependency:
    """Optional dependency facts for CLI presentation helpers."""

    dependency_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def dependency_ids() -> Tuple[str, ...]:
    """Return canonical CLI presentation dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> PresentationDependency:
    """Return one CLI presentation dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field='dependency')


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field='dependency')


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, PresentationDependency] = {
    DEPENDENCY_RICH: PresentationDependency(
        dependency_id=DEPENDENCY_RICH,
        package=ecosystem_optional_dependency_descriptor(
            'rich',
            dependency_id=DEPENDENCY_RICH,
            optional_extra=DEPENDENCY_RICH,
        ),
        capabilities=('terminal.rich_text',),
    ),
    DEPENDENCY_TQDM: PresentationDependency(
        dependency_id=DEPENDENCY_TQDM,
        package=ecosystem_optional_dependency_descriptor(
            'tqdm',
            dependency_id=DEPENDENCY_TQDM,
            optional_extra=DEPENDENCY_TQDM,
        ),
        capabilities=('terminal.progress',),
    ),
}
