"""Canonical stdlib optional dependency registry.

Responsibility: hold stdlib utility backend package facts outside narrow logging backends.
Usage: import from casting, config, interop, runtime, and text helpers.
Boundary: static dependency metadata only; no optional backend imports or helper behavior.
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

DEPENDENCY_BIDICT = 'bidict'
DEPENDENCY_DATEUTIL = 'python-dateutil'
DEPENDENCY_DOTENV = 'python-dotenv'
DEPENDENCY_DYNACONF = 'dynaconf'
DEPENDENCY_FILELOCK = 'filelock'
DEPENDENCY_HUMANIZE = 'humanize'
DEPENDENCY_INFLECTION = 'inflection'
DEPENDENCY_JOBLIB = 'joblib'
DEPENDENCY_MARSHMALLOW = 'marshmallow'
DEPENDENCY_MSGPACK = 'msgpack'
DEPENDENCY_MSGSPEC = 'msgspec'
DEPENDENCY_ORJSON = 'orjson'
DEPENDENCY_PYDANTIC = 'pydantic'
DEPENDENCY_PYDANTIC_ANY = 'pydantic-any'
DEPENDENCY_PYDANTIC_V2 = 'pydantic-v2'
DEPENDENCY_TOMLI_W = 'tomli-w'

# ============================================================================
# Public API
# ============================================================================


@frozen
class StdlibDependency:
    """Optional dependency facts for stdlib utility backends."""

    dependency_id: str
    package: OptionalDependencyDescriptor
    capabilities: Tuple[str, ...]


def dependency_ids() -> Tuple[str, ...]:
    """Return canonical stdlib optional dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> StdlibDependency:
    """Return one stdlib optional dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field='dependency')


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field='dependency')


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, StdlibDependency] = {
    DEPENDENCY_BIDICT: StdlibDependency(
        dependency_id=DEPENDENCY_BIDICT,
        package=ecosystem_optional_dependency_descriptor(
            'bidict',
            dependency_id=DEPENDENCY_BIDICT,
            optional_extra=DEPENDENCY_BIDICT,
        ),
        capabilities=('collection.bidirectional_map',),
    ),
    DEPENDENCY_DATEUTIL: StdlibDependency(
        dependency_id=DEPENDENCY_DATEUTIL,
        package=ecosystem_optional_dependency_descriptor(
            'python-dateutil',
            dependency_id=DEPENDENCY_DATEUTIL,
            optional_extra='datetime',
        ),
        capabilities=('datetime.iso_parse_extended',),
    ),
    DEPENDENCY_DOTENV: StdlibDependency(
        dependency_id=DEPENDENCY_DOTENV,
        package=ecosystem_optional_dependency_descriptor(
            'python-dotenv',
            dependency_id=DEPENDENCY_DOTENV,
            optional_extra='config',
        ),
        capabilities=('config.dotenv',),
    ),
    DEPENDENCY_DYNACONF: StdlibDependency(
        dependency_id=DEPENDENCY_DYNACONF,
        package=ecosystem_optional_dependency_descriptor(
            'dynaconf',
            dependency_id=DEPENDENCY_DYNACONF,
            optional_extra='config',
        ),
        capabilities=('config.dynaconf',),
    ),
    DEPENDENCY_FILELOCK: StdlibDependency(
        dependency_id=DEPENDENCY_FILELOCK,
        package=ecosystem_optional_dependency_descriptor(
            'filelock',
            dependency_id=DEPENDENCY_FILELOCK,
            optional_extra=DEPENDENCY_FILELOCK,
        ),
        capabilities=('runtime.file_lock',),
    ),
    DEPENDENCY_HUMANIZE: StdlibDependency(
        dependency_id=DEPENDENCY_HUMANIZE,
        package=ecosystem_optional_dependency_descriptor(
            'humanize',
            dependency_id=DEPENDENCY_HUMANIZE,
            optional_extra=DEPENDENCY_HUMANIZE,
        ),
        capabilities=('text.human_number',),
    ),
    DEPENDENCY_INFLECTION: StdlibDependency(
        dependency_id=DEPENDENCY_INFLECTION,
        package=ecosystem_optional_dependency_descriptor(
            'inflection',
            dependency_id=DEPENDENCY_INFLECTION,
            optional_extra=DEPENDENCY_INFLECTION,
        ),
        capabilities=('text.case_conversion',),
    ),
    DEPENDENCY_JOBLIB: StdlibDependency(
        dependency_id=DEPENDENCY_JOBLIB,
        package=ecosystem_optional_dependency_descriptor(
            'joblib',
            dependency_id=DEPENDENCY_JOBLIB,
            optional_extra='parallel',
        ),
        capabilities=('runtime.parallel.local',),
    ),
    DEPENDENCY_MARSHMALLOW: StdlibDependency(
        dependency_id=DEPENDENCY_MARSHMALLOW,
        package=ecosystem_optional_dependency_descriptor(
            'marshmallow',
            dependency_id=DEPENDENCY_MARSHMALLOW,
            optional_extra=DEPENDENCY_MARSHMALLOW,
        ),
        capabilities=('validation.marshmallow',),
    ),
    DEPENDENCY_MSGPACK: StdlibDependency(
        dependency_id=DEPENDENCY_MSGPACK,
        package=ecosystem_optional_dependency_descriptor(
            'msgpack',
            dependency_id=DEPENDENCY_MSGPACK,
            optional_extra=DEPENDENCY_MSGPACK,
        ),
        capabilities=('serialization.msgpack',),
    ),
    DEPENDENCY_MSGSPEC: StdlibDependency(
        dependency_id=DEPENDENCY_MSGSPEC,
        package=ecosystem_optional_dependency_descriptor(
            'msgspec',
            dependency_id=DEPENDENCY_MSGSPEC,
            optional_extra=DEPENDENCY_MSGSPEC,
        ),
        capabilities=('serialization.msgspec_json', 'serialization.msgspec_msgpack'),
    ),
    DEPENDENCY_ORJSON: StdlibDependency(
        dependency_id=DEPENDENCY_ORJSON,
        package=ecosystem_optional_dependency_descriptor(
            'orjson',
            dependency_id=DEPENDENCY_ORJSON,
            optional_extra=DEPENDENCY_ORJSON,
        ),
        capabilities=('serialization.json_fast',),
    ),
    DEPENDENCY_PYDANTIC: StdlibDependency(
        dependency_id=DEPENDENCY_PYDANTIC,
        package=ecosystem_optional_dependency_descriptor(
            'pydantic',
            dependency_id=DEPENDENCY_PYDANTIC,
            optional_extra=DEPENDENCY_PYDANTIC,
            requirement="pydantic>=1.10.26,<2; python_version >= '3.7'",
            runtime_version_spec='>=1.7.4,<2',
            selection_rationale=(
                'stdlib pydantic extra is the v1 compatibility track; '
                'pydantic-v2 and pydantic-any probes cover runtime-present v2'
            ),
        ),
        capabilities=('validation.pydantic.v1', 'config.pydantic.v1'),
    ),
    DEPENDENCY_PYDANTIC_ANY: StdlibDependency(
        dependency_id=DEPENDENCY_PYDANTIC_ANY,
        package=ecosystem_optional_dependency_descriptor(
            'pydantic',
            dependency_id=DEPENDENCY_PYDANTIC_ANY,
            requirement='pydantic>=1.7.4',
            runtime_version_spec='>=1.7.4',
            selection_rationale='runtime probe accepts either pydantic v1 or v2',
        ),
        capabilities=('validation.pydantic.any', 'config.pydantic.any'),
    ),
    DEPENDENCY_PYDANTIC_V2: StdlibDependency(
        dependency_id=DEPENDENCY_PYDANTIC_V2,
        package=ecosystem_optional_dependency_descriptor(
            'pydantic',
            dependency_id=DEPENDENCY_PYDANTIC_V2,
            requirement="pydantic>=2.13.3; python_version >= '3.9'",
            runtime_version_spec='>=2',
            selection_rationale=(
                'py37 retains pydantic>=2.5.3,<2.6; py38 retains pydantic>=2.10.6,<2.11'
            ),
        ),
        capabilities=('validation.pydantic.v2', 'config.pydantic.v2'),
    ),
    DEPENDENCY_TOMLI_W: StdlibDependency(
        dependency_id=DEPENDENCY_TOMLI_W,
        package=ecosystem_optional_dependency_descriptor(
            'tomli-w',
            dependency_id=DEPENDENCY_TOMLI_W,
            optional_extra='config',
        ),
        capabilities=('config.toml_write',),
    ),
}
