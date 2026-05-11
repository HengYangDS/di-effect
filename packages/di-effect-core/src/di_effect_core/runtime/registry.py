"""Canonical security dependency registry.

Responsibility: hold optional security package facts shared by security helpers.
Usage: import from security helpers, dependency probes, and drift tests.
Boundary: static dependency metadata only; no security package imports or crypto behavior.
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

DEPENDENCY_BCRYPT = 'bcrypt'
DEPENDENCY_CRYPTOGRAPHY = 'cryptography'
DEPENDENCY_PYJWT = 'pyjwt'

# ============================================================================
# Public API
# ============================================================================


@frozen
class SecurityDependency:
    """Optional dependency facts for security packages."""

    dependency_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def dependency_ids() -> Tuple[str, ...]:
    """Return canonical security dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> SecurityDependency:
    """Return one security dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field='dependency')


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field='dependency')


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, SecurityDependency] = {
    DEPENDENCY_BCRYPT: SecurityDependency(
        dependency_id=DEPENDENCY_BCRYPT,
        package=ecosystem_optional_dependency_descriptor(
            'bcrypt',
            dependency_id=DEPENDENCY_BCRYPT,
            optional_extra=DEPENDENCY_BCRYPT,
        ),
        capabilities=('password.hash', 'password.verify'),
    ),
    DEPENDENCY_CRYPTOGRAPHY: SecurityDependency(
        dependency_id=DEPENDENCY_CRYPTOGRAPHY,
        package=ecosystem_optional_dependency_descriptor(
            'cryptography',
            dependency_id=DEPENDENCY_CRYPTOGRAPHY,
            optional_extra=DEPENDENCY_CRYPTOGRAPHY,
        ),
        capabilities=('crypto.primitives',),
    ),
    DEPENDENCY_PYJWT: SecurityDependency(
        dependency_id=DEPENDENCY_PYJWT,
        package=ecosystem_optional_dependency_descriptor(
            'pyjwt',
            dependency_id=DEPENDENCY_PYJWT,
            optional_extra=DEPENDENCY_PYJWT,
        ),
        capabilities=('jwt.encode', 'jwt.decode'),
    ),
}
