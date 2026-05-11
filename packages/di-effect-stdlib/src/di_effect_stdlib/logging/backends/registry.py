"""Canonical stdlib logging dependency registry.

Responsibility: hold optional logging backend package facts shared by stdlib logging modules.
Usage: import from logging core/output helpers, dependency probes, and drift tests.
Boundary: static dependency metadata only; no structlog, rich, or logging backend imports.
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
DEPENDENCY_STRUCTLOG = 'structlog'

# ============================================================================
# Public API
# ============================================================================


@frozen
class LoggingDependency:
    """Optional dependency facts for stdlib logging backends."""

    dependency_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def dependency_ids() -> Tuple[str, ...]:
    """Return canonical stdlib logging dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> LoggingDependency:
    """Return one stdlib logging dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field='dependency')


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field='dependency')


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, LoggingDependency] = {
    DEPENDENCY_RICH: LoggingDependency(
        dependency_id=DEPENDENCY_RICH,
        package=ecosystem_optional_dependency_descriptor(
            'rich',
            dependency_id=DEPENDENCY_RICH,
            optional_extra='logging',
        ),
        capabilities=('console.color', 'traceback.rich'),
    ),
    DEPENDENCY_STRUCTLOG: LoggingDependency(
        dependency_id=DEPENDENCY_STRUCTLOG,
        package=ecosystem_optional_dependency_descriptor(
            'structlog',
            dependency_id=DEPENDENCY_STRUCTLOG,
            optional_extra='logging',
        ),
        capabilities=('logging.structured', 'context.binding'),
    ),
}
