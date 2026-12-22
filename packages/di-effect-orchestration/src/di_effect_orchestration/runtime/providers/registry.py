"""Canonical orchestration provider registry.

Responsibility: hold provider facets that must stay shared across projections.
Usage: import from orchestration runtime, optional-dependency helpers, and drift tests.
Boundary: static provider metadata only; no provider SDK imports or lifecycle operations.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_core.optional.catalog import ecosystem_version_pin
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement
from di_effect_orchestration.contracts.adapters import CAP_ASSETS
from di_effect_orchestration.contracts.adapters import CAP_EXPORT
from di_effect_orchestration.contracts.adapters import CAP_EXPORT_FORMAT_DAG
from di_effect_orchestration.contracts.adapters import CAP_EXPORT_FORMAT_DEFINITION
from di_effect_orchestration.contracts.adapters import CAP_EXPORT_FORMAT_PAYLOAD
from di_effect_orchestration.contracts.adapters import CAP_POLICY_MAPPING
from di_effect_orchestration.contracts.adapters import CAP_RUNTIME_CONTEXT
from di_effect_orchestration.runtime.providers.model.descriptors import OrchestrationProvider
from di_effect_orchestration.runtime.providers.model.facets import ProviderImage
from di_effect_orchestration.runtime.providers.model.facets import ProviderPackage
from di_effect_orchestration.runtime.providers.model.policy_bindings import ProviderPolicyBinding

# ============================================================================
# Types and Constants
# ============================================================================

PROVIDER_AIRFLOW = "airflow"
PROVIDER_DAGSTER = "dagster"
PROVIDER_PREFECT = "prefect"
PROVIDER_DOLPHINSCHEDULER = "dolphinscheduler"

# ============================================================================
# Public API
# ============================================================================


def provider_ids() -> tuple[str, ...]:
    """Return canonical orchestration provider ids."""
    return registry_ids(_PROVIDERS)


def provider_descriptor(provider: str) -> OrchestrationProvider:
    """Return one provider descriptor."""
    return registry_record(_PROVIDERS, provider, field="provider")


def provider_policy_bindings(provider: str) -> tuple[ProviderPolicyBinding, ...]:
    """Return policy bindings for one provider."""
    return provider_descriptor(provider).policy_bindings


def provider_requirement(provider: str) -> str:
    """Return the optional dependency requirement for one provider."""
    return registry_requirement(_PROVIDERS, provider, field="provider")


def provider_image_reference(provider: str) -> str | None:
    """Return the local-stack image reference for one provider when one is tracked."""
    image = provider_descriptor(provider).image
    return image.reference if image is not None else None


# ============================================================================
# Private Helpers
# ============================================================================


def _provider_package(
    package: str,
    *,
    runtime_packages: tuple[str, ...] = (),
) -> ProviderPackage:
    """Bind one shared ecosystem package record to an orchestration provider package facet."""
    return ProviderPackage(
        dependency=ecosystem_optional_dependency_descriptor(package),
        runtime_packages=runtime_packages,
    )


def _versioned_image_tag(package: str, *, suffix: str = "") -> str:
    """Return an image tag derived from the shared package version fact."""
    record = ecosystem_package_record(package)
    return f"{record.latest_supported_version}{suffix}"


# ============================================================================
# Module State
# ============================================================================

_PROVIDERS: Mapping[str, OrchestrationProvider] = {
    PROVIDER_AIRFLOW: OrchestrationProvider(
        provider_id=PROVIDER_AIRFLOW,
        package=_provider_package("apache-airflow"),
        optional_extra=PROVIDER_AIRFLOW,
        export_formats=("dict", "dag"),
        capabilities=(
            CAP_EXPORT,
            CAP_POLICY_MAPPING,
            CAP_RUNTIME_CONTEXT,
            CAP_EXPORT_FORMAT_DAG,
        ),
        image=ProviderImage(
            repository="mirror.gcr.io/apache/airflow",
            tag=_versioned_image_tag("apache-airflow", suffix="-python3.12"),
        ),
        policy_bindings=(
            ProviderPolicyBinding("resource.queue", "pool"),
            ProviderPolicyBinding("resource.concurrency", "pool_slots"),
            ProviderPolicyBinding("sla.max_duration_s", "sla_s"),
            ProviderPolicyBinding("resource.cpu", "cpu"),
            ProviderPolicyBinding("resource.memory_mb", "memory_mb"),
        ),
    ),
    PROVIDER_DAGSTER: OrchestrationProvider(
        provider_id=PROVIDER_DAGSTER,
        package=_provider_package(
            "dagster",
            runtime_packages=(
                ecosystem_version_pin("dagster"),
                ecosystem_version_pin("dagster-webserver"),
            ),
        ),
        optional_extra=PROVIDER_DAGSTER,
        export_formats=("dict", "job", "definitions"),
        capabilities=(
            CAP_EXPORT,
            CAP_POLICY_MAPPING,
            CAP_RUNTIME_CONTEXT,
            CAP_ASSETS,
            CAP_EXPORT_FORMAT_DEFINITION,
        ),
        policy_bindings=(
            ProviderPolicyBinding("resource.queue", "resource.queue", "run_tags"),
            ProviderPolicyBinding("release.version", "release.version", "run_tags"),
            ProviderPolicyBinding("resource.cpu", "resource.cpu", "run_tags"),
            ProviderPolicyBinding("resource.memory_mb", "resource.memory_mb", "run_tags"),
            ProviderPolicyBinding(
                "resource.service_account", "resource.service_account", "run_tags"
            ),
            ProviderPolicyBinding("resource.priority", "resource.priority", "run_tags"),
            ProviderPolicyBinding("resource.concurrency", "max_concurrency"),
            ProviderPolicyBinding("sla.max_duration_s", "sla_s"),
            ProviderPolicyBinding(
                "backfill.max_runs",
                "max_concurrency",
                skip_when_present="resource.concurrency",
            ),
        ),
    ),
    PROVIDER_PREFECT: OrchestrationProvider(
        provider_id=PROVIDER_PREFECT,
        package=_provider_package("prefect"),
        optional_extra=PROVIDER_PREFECT,
        export_formats=("dict", "flow", "deployment", "registration"),
        capabilities=(
            CAP_EXPORT,
            CAP_POLICY_MAPPING,
            CAP_RUNTIME_CONTEXT,
        ),
        image=ProviderImage(
            repository="prefecthq/prefect",
            tag=_versioned_image_tag("prefect", suffix="-python3.12"),
        ),
        policy_bindings=(
            ProviderPolicyBinding("resource.queue", "work_pool"),
            ProviderPolicyBinding("resource.concurrency", "concurrency_limit"),
            ProviderPolicyBinding("sla.max_duration_s", "timeout_s"),
            ProviderPolicyBinding(
                "backfill.max_runs",
                "concurrency_limit",
                skip_when_present="resource.concurrency",
            ),
        ),
    ),
    PROVIDER_DOLPHINSCHEDULER: OrchestrationProvider(
        provider_id=PROVIDER_DOLPHINSCHEDULER,
        package=_provider_package("apache-dolphinscheduler"),
        optional_extra=PROVIDER_DOLPHINSCHEDULER,
        export_formats=("dict", "payload", "definition"),
        capabilities=(
            CAP_EXPORT,
            CAP_POLICY_MAPPING,
            CAP_RUNTIME_CONTEXT,
            CAP_EXPORT_FORMAT_PAYLOAD,
            CAP_EXPORT_FORMAT_DEFINITION,
        ),
        image=ProviderImage(
            repository="apache/dolphinscheduler-standalone-server",
            tag="3.4.2",
        ),
        policy_bindings=(
            ProviderPolicyBinding("resource.queue", "worker_group"),
            ProviderPolicyBinding("resource.concurrency", "max_running"),
            ProviderPolicyBinding("sla.max_duration_s", "timeout_s"),
            ProviderPolicyBinding(
                "backfill.max_runs",
                "max_running",
                skip_when_present="resource.concurrency",
            ),
        ),
    ),
}
