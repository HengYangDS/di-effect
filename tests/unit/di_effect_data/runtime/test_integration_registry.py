"""Tests for data-runtime integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_data.runtime.integrations.dependencies import data_runtime_dependency_probe
from di_effect_data.runtime.integrations.registry import DEPENDENCY_FTP
from di_effect_data.runtime.integrations.registry import dependency_descriptor
from di_effect_data.runtime.integrations.registry import dependency_requirement
from di_effect_data.runtime.integrations.registry import package_dependency_ids
from di_effect_stdlib.config.loaders.formats.toml import load_toml_mapping

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return the repository root."""
    return Path(__file__).resolve().parents[4]


def _requirements_profile_for_extra(extra: str) -> str:
    """Return the generated optional requirements profile for one data-runtime extra."""
    if extra == 'kafka':
        return 'orchestration'
    return 'dataeng'


# ============================================================================
# Tests
# ============================================================================


def test_data_runtime_registry_records_latest_supported_versions() -> None:
    for dependency in package_dependency_ids():
        package = dependency_descriptor(dependency).package
        assert package is not None
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version
    assert dependency_descriptor(DEPENDENCY_FTP).package is None


def test_ftp_is_stdlib_network_capability_without_python_requirement() -> None:
    with pytest.raises(ValueError, match='not backed by a Python optional dependency'):
        dependency_requirement(DEPENDENCY_FTP)


def test_data_runtime_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in package_dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = data_runtime_dependency_probe(dependency)

        assert descriptor.package is not None
        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_data_runtime_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping(
        _repo_root() / 'packages/di-effect-data/pyproject.toml',
        encoding='utf-8',
    )
    optional_dependencies = pyproject['project']['optional-dependencies']

    for dependency in package_dependency_ids():
        descriptor = dependency_descriptor(dependency)
        assert descriptor.package is not None
        extra = descriptor.package.optional_extra
        assert extra is not None
        assert descriptor.package.requirement in optional_dependencies[extra]


def test_generated_requirements_follow_data_runtime_registry() -> None:
    root = _repo_root()
    profile_text = {}
    for dependency in package_dependency_ids():
        descriptor = dependency_descriptor(dependency)
        assert descriptor.package is not None
        extra = descriptor.package.optional_extra
        assert extra is not None
        profile = _requirements_profile_for_extra(extra)
        text = profile_text.setdefault(
            profile,
            (
                root / '.config/requirements' / f'requirements-optional-pydantic2-{profile}.txt'
            ).read_text(encoding='utf-8'),
        )
        assert descriptor.package.requirement in text


def test_data_runtime_surfaces_do_not_redeclare_optional_dependency_facts() -> None:
    root = _repo_root()
    paths = (
        root / 'packages/di-effect-data/src/di_effect_data/io/storage/delta.py',
        root / 'packages/di-effect-data/src/di_effect_data/io/storage/filesystem.py',
        root / 'packages/di-effect-data/src/di_effect_data/io/streaming/kafka/consumer.py',
        root / 'packages/di-effect-data/src/di_effect_data/io/tabular/dependencies.py',
        root / 'packages/di-effect-data/src/di_effect_data/memmap/runtime/dependencies.py',
        root / 'packages/di-effect-data/src/di_effect_data/pipeline/spec/schedule.py',
        root / 'packages/di-effect-data/src/di_effect_data/quality/engines.py',
        root / 'packages/di-effect-data/src/di_effect_data/runtime/clients.py',
    )

    for path in paths:
        text = path.read_text(encoding='utf-8')
        assert 'optional(' not in text
