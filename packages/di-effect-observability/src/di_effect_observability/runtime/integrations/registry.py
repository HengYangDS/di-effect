"""Canonical observability integration registry.

Responsibility: hold telemetry and metrics SDK facts shared by observability plugins.
Usage: import from observability plugins, optional dependency helpers, and drift tests.
Boundary: static integration metadata only; no Prometheus or OpenTelemetry imports.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from importlib import metadata

from attrs import frozen

from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement

# ============================================================================
# Types and Constants
# ============================================================================

DEPENDENCY_OPENTELEMETRY_API = "opentelemetry-api"
DEPENDENCY_OPENTELEMETRY_SDK = "opentelemetry-sdk"
DEPENDENCY_PROMETHEUS = "prometheus"
DEPENDENCY_PSUTIL = "psutil"
DEPENDENCY_STDLIB_LOGGING = "stdlib-logging"
DEPENDENCY_STRUCTLOG = "structlog"

# ============================================================================
# Public API
# ============================================================================


@frozen
class ObservabilityDependency:
    """Optional dependency facts for observability SDKs."""

    dependency_id: str
    package: OptionalDependencyDescriptor
    capabilities: tuple[str, ...]


def dependency_ids() -> tuple[str, ...]:
    """Return canonical observability dependency ids."""
    return registry_ids(_DEPENDENCIES)


def dependency_descriptor(dependency: str) -> ObservabilityDependency:
    """Return one observability dependency descriptor."""
    return registry_record(_DEPENDENCIES, dependency, field="dependency")


def dependency_requirement(dependency: str) -> str:
    """Return the latest-supported optional dependency requirement."""
    return registry_requirement(_DEPENDENCIES, dependency, field="dependency")


# ============================================================================
# Module State
# ============================================================================

_DEPENDENCIES: Mapping[str, ObservabilityDependency] = {
    DEPENDENCY_OPENTELEMETRY_API: ObservabilityDependency(
        dependency_id=DEPENDENCY_OPENTELEMETRY_API,
        package=ecosystem_optional_dependency_descriptor(
            "opentelemetry-api",
            dependency_id=DEPENDENCY_OPENTELEMETRY_API,
            optional_extra="otel",
        ),
        capabilities=("tracing.api", "metrics.api", "context.propagation"),
    ),
    DEPENDENCY_OPENTELEMETRY_SDK: ObservabilityDependency(
        dependency_id=DEPENDENCY_OPENTELEMETRY_SDK,
        package=ecosystem_optional_dependency_descriptor(
            "opentelemetry-sdk",
            dependency_id=DEPENDENCY_OPENTELEMETRY_SDK,
            optional_extra="otel",
        ),
        capabilities=("tracing.export", "metrics.export", "sdk.resource"),
    ),
    DEPENDENCY_PROMETHEUS: ObservabilityDependency(
        dependency_id=DEPENDENCY_PROMETHEUS,
        package=ecosystem_optional_dependency_descriptor(
            "prometheus-client",
            dependency_id=DEPENDENCY_PROMETHEUS,
            optional_extra="metrics",
        ),
        capabilities=("metrics.counter", "metrics.histogram", "prometheus.export"),
    ),
    DEPENDENCY_PSUTIL: ObservabilityDependency(
        dependency_id=DEPENDENCY_PSUTIL,
        package=ecosystem_optional_dependency_descriptor(
            "psutil",
            dependency_id=DEPENDENCY_PSUTIL,
            optional_extra="resources",
        ),
        capabilities=("resource.cpu", "resource.memory", "resource.process"),
    ),
    DEPENDENCY_STDLIB_LOGGING: ObservabilityDependency(
        dependency_id=DEPENDENCY_STDLIB_LOGGING,
        package=ecosystem_optional_dependency_descriptor(
            "di-effect-stdlib",
            dependency_id=DEPENDENCY_STDLIB_LOGGING,
            import_path="di_effect_stdlib.logging.core",
            optional_extra="stdlib",
            # The build floors the `stdlib` extra at this package's version; the probe checks it.
            runtime_version_spec=f">={metadata.version('di-effect-observability')}",
        ),
        capabilities=("logging.configured", "logging.structured"),
    ),
    DEPENDENCY_STRUCTLOG: ObservabilityDependency(
        dependency_id=DEPENDENCY_STRUCTLOG,
        package=ecosystem_optional_dependency_descriptor(
            "structlog",
            dependency_id=DEPENDENCY_STRUCTLOG,
            optional_extra="logging",
        ),
        capabilities=("logging.structured", "context.binding"),
    ),
}
