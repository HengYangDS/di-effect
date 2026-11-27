"""Tests for provider optional dependencies."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_orchestration.runtime.providers.dependencies as dependencies_module
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.dependencies import OptionalDependencyProbe
from di_effect_orchestration.runtime.providers.registry import PROVIDER_AIRFLOW
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DAGSTER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_DOLPHINSCHEDULER
from di_effect_orchestration.runtime.providers.registry import PROVIDER_PREFECT
from di_effect_orchestration.runtime.providers.registry import provider_descriptor
from di_effect_orchestration.runtime.providers.registry import provider_ids

# ============================================================================
# Tests
# ============================================================================


def test_provider_available_supports_overrides_for_all_registry_providers() -> None:
    for provider in provider_ids():
        assert dependencies_module.provider_available(provider, True) is True
        assert dependencies_module.provider_available(provider, False) is False


def test_provider_optional_dependencies_are_derived_from_registry() -> None:
    for provider in provider_ids():
        descriptor = provider_descriptor(provider)
        probe = dependencies_module.provider_dependency_probe(provider)

        assert probe.dependency_id == descriptor.provider_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path
        assert (
            dependencies_module.provider_optional_dependency(provider) is probe.optional_dependency
        )


def test_require_provider_dependency_wraps_broken_provider_import(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _BadOptional:
        @property
        def available(self) -> bool:
            return True

        @property
        def version(self) -> None:
            return None

        def require(self, feature: str = "") -> NoReturn:
            del feature
            raise RuntimeError("boom")

        def __enter__(self) -> NoReturn:
            return self.require()

        def __exit__(self, *_: object) -> None:
            return None

    dependencies = dict(dependencies_module._PROVIDER_DEPENDENCIES)
    probe = dependencies[PROVIDER_AIRFLOW]
    dependencies[PROVIDER_AIRFLOW] = OptionalDependencyProbe(
        dependency_id=probe.dependency_id,
        distribution=probe.distribution,
        import_path=probe.import_path,
        optional_dependency=_BadOptional(),
    )
    monkeypatch.setattr(dependencies_module, "_PROVIDER_DEPENDENCIES", dependencies)

    with pytest.raises(DependencyError) as excinfo:
        dependencies_module.require_provider_dependency(
            PROVIDER_AIRFLOW,
            feature="airflow",
            label="airflow",
        )

    assert "Failed to import airflow" in str(excinfo.value)


def test_named_provider_ids_keep_expected_optional_dependency_order() -> None:
    assert provider_ids() == (
        PROVIDER_AIRFLOW,
        PROVIDER_DAGSTER,
        PROVIDER_PREFECT,
        PROVIDER_DOLPHINSCHEDULER,
    )
