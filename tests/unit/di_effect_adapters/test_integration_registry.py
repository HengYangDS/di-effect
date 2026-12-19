"""Tests for adapter integration registry drift boundaries."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.integrations.dependencies import adapter_dependency_probe
from di_effect_adapters.integrations.registry import DEPENDENCY_REDIS_ASYNCIO
from di_effect_adapters.integrations.registry import dependency_descriptor
from di_effect_adapters.integrations.registry import dependency_ids
from di_effect_core.optional.catalog import ecosystem_package_record
from tests._factories import registry_probe_sources
from tests._factories import repository_root
from tests._toml import load_toml_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_adapter_registry_records_latest_supported_versions() -> None:
    for dependency in dependency_ids():
        package = dependency_descriptor(dependency).package
        catalog_package = ecosystem_package_record(package.distribution)

        assert package.latest_supported_version == catalog_package.latest_supported_version
    assert dependency_descriptor(DEPENDENCY_REDIS_ASYNCIO).package.import_path == "redis.asyncio"


def test_adapter_optional_dependencies_are_derived_from_registry() -> None:
    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        probe = adapter_dependency_probe(dependency)

        assert probe.dependency_id == descriptor.dependency_id
        assert probe.distribution == descriptor.package.distribution
        assert probe.import_path == descriptor.package.import_path


def test_adapter_registry_is_pyproject_optional_dependency_authority() -> None:
    pyproject = load_toml_mapping_file(
        repository_root() / "packages/di-effect-adapters/pyproject.toml",
        encoding="utf-8",
    )
    optional_dependencies = pyproject["project"]["optional-dependencies"]

    for dependency in dependency_ids():
        descriptor = dependency_descriptor(dependency)
        extra = descriptor.package.optional_extra
        assert extra is not None
        assert descriptor.package.requirement in optional_dependencies[extra]


def test_adapter_surfaces_do_not_redeclare_optional_dependency_facts() -> None:
    root = repository_root()
    paths = (
        root / "packages/di-effect-adapters/src/di_effect_adapters/cache/redis.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/messaging/kafka.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/messaging/postgres.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/messaging/rabbitmq.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/network/http.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/storage/credentials.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/storage/filesystem.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/storage/oss.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/storage/sftp.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/database/backends/duckdb.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/database/backends/mssql.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/database/backends/mysql.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/database/backends/postgres.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/database/sqlalchemy/driver.py",
        root
        / "packages/di-effect-adapters/src/di_effect_adapters/database/execution/adbc/executor.py",
        root
        / "packages/di-effect-adapters/src/di_effect_adapters"
        / "database/dolphindb/sessions/factory.py",
    )

    expected = {"di_effect_adapters.integrations.registry"}
    probe_paths = {
        "cache/redis.py",
        "messaging/postgres.py",
        "storage/credentials.py",
        "storage/filesystem.py",
        "storage/oss.py",
        "database/backends/duckdb.py",
        "database/backends/mssql.py",
        "database/backends/mysql.py",
        "database/backends/postgres.py",
        "database/sqlalchemy/driver.py",
        "database/execution/adbc/executor.py",
        "database/dolphindb/sessions/factory.py",
    }

    for path in paths:
        relative = (
            path.relative_to(root)
            .as_posix()
            .removeprefix("packages/di-effect-adapters/src/di_effect_adapters/")
        )
        assert registry_probe_sources(path) == (expected if relative in probe_paths else set()), (
            relative
        )
