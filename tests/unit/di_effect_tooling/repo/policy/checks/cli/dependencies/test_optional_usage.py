"""Tests for optional dependency usage scanning."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.policy.checks.cli.dependencies.optional.usage as module

# ============================================================================
# Tests
# ============================================================================


def test_scan_optional_usage_text_collects_literal_optional_calls() -> None:
    text = "_RICH = optional('rich')\n"

    assert module._scan_optional_usage_text(text, filename='demo.py') == {'rich'}  # noqa: SLF001


def test_scan_optional_usage_collects_registry_backed_optional_handles(tmp_path: Path) -> None:
    src_dir = tmp_path / 'src'
    registry = src_dir / 'demo' / 'runtime' / 'provider_registry.py'
    registry.parent.mkdir(parents=True)
    registry.write_text(
        """


def _provider_package(package):
    return ProviderPackage(dependency=ecosystem_optional_dependency_descriptor(package))


_PROVIDERS = {
    'airflow': OrchestrationProvider(
        package=_provider_package('apache-airflow'),
    ),
    'dagster': OrchestrationProvider(
        package=_provider_package('dagster'),
    ),
}
""",
        encoding='utf-8',
    )
    optional_helpers = src_dir / 'demo' / 'platforms' / 'optional.py'
    optional_helpers.parent.mkdir(parents=True)
    optional_helpers.write_text(
        """


def _optional_dependency(provider):
    package = provider_descriptor(provider).package
    return optional(package.distribution, import_path=package.import_path)
""",
        encoding='utf-8',
    )

    assert module._scan_optional_usage(src_dir) == {'apache-airflow', 'dagster'}  # noqa: SLF001


def test_scan_optional_usage_collects_catalog_descriptor_probe_registries(
    tmp_path: Path,
) -> None:
    src_dir = tmp_path / 'src'
    registry = src_dir / 'demo' / 'runtime' / 'registry.py'
    registry.parent.mkdir(parents=True)
    registry.write_text(
        """
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor

_PROVIDERS = {
    'openai': Provider(
        package=ecosystem_optional_dependency_descriptor(
            'openai',
            dependency_id='openai',
            optional_extra='openai',
        ),
    ),
}
""",
        encoding='utf-8',
    )
    dependency = src_dir / 'demo' / 'runtime' / 'dependencies.py'
    dependency.write_text(
        """


def _build_dependencies():
    descriptor = provider_descriptor('openai')
    return build_optional_dependency_probe_mapping(
        (descriptor.provider_id, descriptor.package)
    )
""",
        encoding='utf-8',
    )

    assert module._scan_optional_usage(src_dir) == {'openai'}  # noqa: SLF001


def test_scan_optional_usage_collects_static_ecosystem_registries(tmp_path: Path) -> None:
    src_dir = tmp_path / 'src'
    registry = src_dir / 'demo' / 'runtime' / 'registry.py'
    registry.parent.mkdir(parents=True)
    registry.write_text(
        """
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor

_PROVIDERS = {
    'openai': Provider(
        package=ecosystem_optional_dependency_descriptor(
            'openai',
            dependency_id='openai',
            optional_extra='openai',
        ),
    ),
}
""",
        encoding='utf-8',
    )

    assert module._scan_optional_usage(src_dir) == {'openai'}  # noqa: SLF001


def test_scan_optional_usage_collects_ecosystem_catalog_backed_registries(
    tmp_path: Path,
) -> None:
    src_dir = tmp_path / 'src'
    registry = src_dir / 'demo' / 'runtime' / 'registry.py'
    registry.parent.mkdir(parents=True)
    registry.write_text(
        """
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor

_PROVIDERS = {
    'openai': Provider(
        package=ecosystem_optional_dependency_descriptor(
            'openai',
            dependency_id='openai',
            optional_extra='openai',
        ),
    ),
}
""",
        encoding='utf-8',
    )
    dependency = src_dir / 'demo' / 'runtime' / 'dependencies.py'
    dependency.write_text(
        """


def _build_dependencies():
    descriptor = provider_descriptor('openai')
    return build_optional_dependency_probe_record(
        descriptor.package,
        dependency_id=descriptor.provider_id,
    )
""",
        encoding='utf-8',
    )

    assert module._scan_optional_usage(src_dir) == {'openai'}  # noqa: SLF001
