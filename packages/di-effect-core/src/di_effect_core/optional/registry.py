"""Canonical core optional feature registry.

Responsibility: hold optional backend package facts shared by core runtime, graph, and docs helpers.
Usage: import from core feature modules, dependency probes, and drift tests.
Boundary: static dependency metadata only; no optional backend imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Tuple
from typing import TypeVar
from typing import cast

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.normalize.strings import normalize_non_empty_str
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor

# ============================================================================
# Types and Constants
# ============================================================================

_RecordT = TypeVar('_RecordT')
DEPENDENCY_MAKEFUN = 'makefun'
DEPENDENCY_MYST_PARSER = 'myst-parser'
DEPENDENCY_NETWORKX = 'networkx'
DEPENDENCY_ORJSON = 'orjson'
DEPENDENCY_SPHINX = 'sphinx'
DEPENDENCY_SPHINX_RTD_THEME = 'sphinx-rtd-theme'
DEPENDENCY_TENACITY = 'tenacity'
DEPENDENCY_WRAPT = 'wrapt'

# ============================================================================
# Public API
# ============================================================================


@frozen
class CoreOptionalDependency:
    """Optional dependency facts for core feature backends."""

    dependency_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def dependency_ids() -> Tuple[str, ...]:
    """Return canonical core optional dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> CoreOptionalDependency:
    """Return one core optional dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field='dependency')


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field='dependency')


def registry_ids(registry: Mapping[str, object]) -> Tuple[str, ...]:
    """Return canonical ids for one package-local optional dependency registry."""
    return tuple(registry)


def package_registry_ids(
    registry: Mapping[str, object],
    *,
    package_attr: str = 'package',
) -> Tuple[str, ...]:
    """Return registry ids backed by Python optional packages."""
    return tuple(
        dependency_id
        for dependency_id, record in registry.items()
        if getattr(record, package_attr) is not None
    )


def registry_record(
    registry: Mapping[str, _RecordT],
    dependency: str,
    *,
    field: str,
) -> _RecordT:
    """Return one normalized record from a package-local optional dependency registry."""
    dependency_key = normalize_non_empty_str(dependency, field=field)
    try:
        return registry[dependency_key]
    except KeyError as exc:
        raise KeyError(dependency_key) from exc


def registry_requirement(
    registry: Mapping[str, object],
    dependency: str,
    *,
    field: str,
    package_attr: str = 'package',
) -> str:
    """Return the optional dependency requirement for one package-backed registry record."""
    record = registry_record(registry, dependency, field=field)
    package = getattr(record, package_attr)
    if package is None:
        dependency_key = normalize_non_empty_str(dependency, field=field)
        raise ValueError(
            f'{field} {dependency_key!r} is not backed by a Python optional dependency'
        )
    return cast(OptionalDependencyDescriptor, package).requirement


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, CoreOptionalDependency] = {
    DEPENDENCY_MAKEFUN: CoreOptionalDependency(
        dependency_id=DEPENDENCY_MAKEFUN,
        package=ecosystem_optional_dependency_descriptor(
            'makefun',
            dependency_id=DEPENDENCY_MAKEFUN,
            optional_extra=DEPENDENCY_MAKEFUN,
        ),
        capabilities=('wrapping.signature',),
    ),
    DEPENDENCY_MYST_PARSER: CoreOptionalDependency(
        dependency_id=DEPENDENCY_MYST_PARSER,
        package=ecosystem_optional_dependency_descriptor(
            'myst-parser',
            dependency_id=DEPENDENCY_MYST_PARSER,
            optional_extra='docs',
        ),
        capabilities=('docs.markdown',),
    ),
    DEPENDENCY_NETWORKX: CoreOptionalDependency(
        dependency_id=DEPENDENCY_NETWORKX,
        package=ecosystem_optional_dependency_descriptor(
            'networkx',
            dependency_id=DEPENDENCY_NETWORKX,
            optional_extra='graph',
        ),
        capabilities=('graph.cycle_detection',),
    ),
    DEPENDENCY_ORJSON: CoreOptionalDependency(
        dependency_id=DEPENDENCY_ORJSON,
        package=ecosystem_optional_dependency_descriptor(
            'orjson',
            dependency_id=DEPENDENCY_ORJSON,
            optional_extra=DEPENDENCY_ORJSON,
        ),
        capabilities=('graph.json_export',),
    ),
    DEPENDENCY_SPHINX: CoreOptionalDependency(
        dependency_id=DEPENDENCY_SPHINX,
        package=ecosystem_optional_dependency_descriptor(
            'sphinx',
            dependency_id=DEPENDENCY_SPHINX,
            optional_extra='docs',
        ),
        capabilities=('docs.build',),
    ),
    DEPENDENCY_SPHINX_RTD_THEME: CoreOptionalDependency(
        dependency_id=DEPENDENCY_SPHINX_RTD_THEME,
        package=ecosystem_optional_dependency_descriptor(
            'sphinx-rtd-theme',
            dependency_id=DEPENDENCY_SPHINX_RTD_THEME,
            optional_extra='docs',
        ),
        capabilities=('docs.theme',),
    ),
    DEPENDENCY_TENACITY: CoreOptionalDependency(
        dependency_id=DEPENDENCY_TENACITY,
        package=ecosystem_optional_dependency_descriptor(
            'tenacity',
            dependency_id=DEPENDENCY_TENACITY,
            optional_extra='resilience',
        ),
        capabilities=('runtime.retry',),
    ),
    DEPENDENCY_WRAPT: CoreOptionalDependency(
        dependency_id=DEPENDENCY_WRAPT,
        package=ecosystem_optional_dependency_descriptor(
            'wrapt',
            dependency_id=DEPENDENCY_WRAPT,
            optional_extra=DEPENDENCY_WRAPT,
        ),
        capabilities=('wrapping.decorator',),
    ),
}
