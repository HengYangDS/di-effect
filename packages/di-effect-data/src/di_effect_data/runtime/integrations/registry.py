"""Canonical data-runtime integration registry.

Responsibility: hold schedule, stream, tabular, lakehouse, and compute SDK facts for data runtime.
Usage: import from runtime helpers, optional dependency probes, and pyproject drift tests.
Boundary: static dependency metadata only; no dataframe, filesystem, scheduler, or compute imports.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Mapping
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import package_registry_ids
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

DEPENDENCY_CRONITER = 'croniter'
DEPENDENCY_FTP = 'ftp'
DEPENDENCY_HTTP_API = 'api'
DEPENDENCY_DASK = 'dask'
DEPENDENCY_DELTALAKE = 'delta'
DEPENDENCY_FSSPEC = 'fsspec'
DEPENDENCY_KAFKA = 'kafka'
DEPENDENCY_NUMPY = 'numpy'
DEPENDENCY_PANDAS = 'pandas'
DEPENDENCY_POLARS = 'polars'
DEPENDENCY_PYARROW = 'pyarrow'
DEPENDENCY_RAY = 'ray'
DEPENDENCY_SFTP = 'sftp'
INTEGRATION_KIND_COMPUTE = 'compute'
INTEGRATION_KIND_LAKEHOUSE = 'lakehouse'
INTEGRATION_KIND_NETWORK = 'network'
INTEGRATION_KIND_SCHEDULE = 'schedule'
INTEGRATION_KIND_STREAM = 'stream'
INTEGRATION_KIND_TABULAR = 'tabular'

# ============================================================================
# Public API
# ============================================================================


@frozen
class DataRuntimeDependency:
    """Data runtime optional dependency facts."""

    dependency_id: str
    kind: str
    capabilities: Tuple[str, ...]
    package: Optional[OptionalDependencyDescriptor] = None


def dependency_ids() -> Tuple[str, ...]:
    """Return canonical data-runtime dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> DataRuntimeDependency:
    """Return one data-runtime dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field='dependency')


def package_dependency_ids() -> Tuple[str, ...]:
    """Return data-runtime dependencies backed by Python optional packages."""
    return package_registry_ids(_DEPENDENCIES)


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field='dependency')


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, DataRuntimeDependency] = {
    DEPENDENCY_HTTP_API: DataRuntimeDependency(
        dependency_id=DEPENDENCY_HTTP_API,
        kind=INTEGRATION_KIND_NETWORK,
        package=ecosystem_optional_dependency_descriptor(
            'httpx',
            dependency_id=DEPENDENCY_HTTP_API,
            optional_extra=DEPENDENCY_HTTP_API,
        ),
        capabilities=('http.request', 'http.response', 'api.ingress'),
    ),
    DEPENDENCY_CRONITER: DataRuntimeDependency(
        dependency_id=DEPENDENCY_CRONITER,
        kind=INTEGRATION_KIND_SCHEDULE,
        package=ecosystem_optional_dependency_descriptor(
            'croniter',
            dependency_id=DEPENDENCY_CRONITER,
            optional_extra=DEPENDENCY_CRONITER,
        ),
        capabilities=('cron.parse', 'granularity.infer'),
    ),
    DEPENDENCY_KAFKA: DataRuntimeDependency(
        dependency_id=DEPENDENCY_KAFKA,
        kind=INTEGRATION_KIND_STREAM,
        package=ecosystem_optional_dependency_descriptor(
            'kafka-python',
            dependency_id=DEPENDENCY_KAFKA,
            optional_extra=DEPENDENCY_KAFKA,
        ),
        capabilities=('stream.consumer', 'topic.source'),
    ),
    DEPENDENCY_NUMPY: DataRuntimeDependency(
        dependency_id=DEPENDENCY_NUMPY,
        kind=INTEGRATION_KIND_TABULAR,
        package=ecosystem_optional_dependency_descriptor(
            'numpy',
            dependency_id=DEPENDENCY_NUMPY,
            optional_extra='memmap',
        ),
        capabilities=('memmap.array', 'numeric.buffer'),
    ),
    DEPENDENCY_PANDAS: DataRuntimeDependency(
        dependency_id=DEPENDENCY_PANDAS,
        kind=INTEGRATION_KIND_TABULAR,
        package=ecosystem_optional_dependency_descriptor(
            'pandas',
            dependency_id=DEPENDENCY_PANDAS,
            optional_extra=DEPENDENCY_PANDAS,
        ),
        capabilities=('dataframe.create', 'quality.frame', 'tabular.materialize'),
    ),
    DEPENDENCY_POLARS: DataRuntimeDependency(
        dependency_id=DEPENDENCY_POLARS,
        kind=INTEGRATION_KIND_TABULAR,
        package=ecosystem_optional_dependency_descriptor(
            'polars',
            dependency_id=DEPENDENCY_POLARS,
            optional_extra=DEPENDENCY_POLARS,
        ),
        capabilities=('dataframe.create', 'arrow.convert', 'lazy.frame'),
    ),
    DEPENDENCY_PYARROW: DataRuntimeDependency(
        dependency_id=DEPENDENCY_PYARROW,
        kind=INTEGRATION_KIND_TABULAR,
        package=ecosystem_optional_dependency_descriptor(
            'pyarrow',
            dependency_id=DEPENDENCY_PYARROW,
            optional_extra=DEPENDENCY_PYARROW,
        ),
        capabilities=('arrow.table', 'parquet.read-write', 'feather.read-write'),
    ),
    DEPENDENCY_FSSPEC: DataRuntimeDependency(
        dependency_id=DEPENDENCY_FSSPEC,
        kind=INTEGRATION_KIND_LAKEHOUSE,
        package=ecosystem_optional_dependency_descriptor(
            'fsspec',
            dependency_id=DEPENDENCY_FSSPEC,
            optional_extra=DEPENDENCY_FSSPEC,
        ),
        capabilities=('filesystem.open', 'object-store.protocol'),
    ),
    DEPENDENCY_DELTALAKE: DataRuntimeDependency(
        dependency_id=DEPENDENCY_DELTALAKE,
        kind=INTEGRATION_KIND_LAKEHOUSE,
        package=ecosystem_optional_dependency_descriptor(
            'deltalake',
            dependency_id=DEPENDENCY_DELTALAKE,
            optional_extra=DEPENDENCY_DELTALAKE,
        ),
        capabilities=('delta.load', 'delta.write', 'arrow.materialize'),
    ),
    DEPENDENCY_DASK: DataRuntimeDependency(
        dependency_id=DEPENDENCY_DASK,
        kind=INTEGRATION_KIND_COMPUTE,
        package=ecosystem_optional_dependency_descriptor(
            'dask',
            dependency_id=DEPENDENCY_DASK,
            optional_extra=DEPENDENCY_DASK,
        ),
        capabilities=('distributed.client', 'task.compute', 'soda.dask-sql-compatible'),
    ),
    DEPENDENCY_RAY: DataRuntimeDependency(
        dependency_id=DEPENDENCY_RAY,
        kind=INTEGRATION_KIND_COMPUTE,
        package=ecosystem_optional_dependency_descriptor(
            'ray',
            dependency_id=DEPENDENCY_RAY,
            optional_extra=DEPENDENCY_RAY,
        ),
        capabilities=('runtime.init', 'task.compute', 'cluster.shutdown'),
    ),
    DEPENDENCY_FTP: DataRuntimeDependency(
        dependency_id=DEPENDENCY_FTP,
        kind=INTEGRATION_KIND_NETWORK,
        capabilities=('ftp.read', 'ftp.write', 'legacy.vendor-drop'),
    ),
    DEPENDENCY_SFTP: DataRuntimeDependency(
        dependency_id=DEPENDENCY_SFTP,
        kind=INTEGRATION_KIND_NETWORK,
        package=ecosystem_optional_dependency_descriptor(
            'paramiko',
            dependency_id=DEPENDENCY_SFTP,
            optional_extra=DEPENDENCY_SFTP,
        ),
        capabilities=('sftp.read', 'sftp.write', 'secure.vendor-drop'),
    ),
}
