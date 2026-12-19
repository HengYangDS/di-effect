"""Tests for shared optional dependency package catalog."""

# ============================================================================
# Imports
# ============================================================================

import ast
import math
from pathlib import Path

import pytest
from packaging.specifiers import SpecifierSet

import di_effect_core.optional.catalog as catalog
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.catalog import ecosystem_optional_dependency_descriptor
from di_effect_core.optional.catalog import ecosystem_package_ids
from di_effect_core.optional.catalog import ecosystem_package_record
from di_effect_core.optional.catalog import ecosystem_requirement
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.dependencies import build_optional_dependency_probe
from di_effect_core.optional.dependencies import build_optional_dependency_probe_mapping
from di_effect_core.optional.dependencies import build_optional_dependency_probe_record
from di_effect_core.optional.dependencies import optional_dependency_version_spec
from di_effect_core.optional.registry import package_registry_ids
from di_effect_core.optional.registry import registry_ids
from di_effect_core.optional.registry import registry_record
from di_effect_core.optional.registry import registry_requirement
from tests._factories import is_declaration_only_module
from tests._factories import repository_root
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_ecosystem_package_catalog_records_shared_package_facts() -> None:
    package = ecosystem_package_record("kafka-python")

    assert package.distribution == "kafka-python"
    assert package.import_path == "kafka"
    assert package.latest_supported_version == "2.3.2"
    assert ecosystem_requirement("kafka-python") == "kafka-python>=2.3.2"


def test_dask_compute_requires_the_current_release_line() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        "dask",
        dependency_id="compute-dask",
        optional_extra="dask",
    )
    specifier = SpecifierSet(optional_dependency_version_spec(descriptor))

    assert "2026.8.0" in specifier
    assert "2023.7.1" not in specifier


def test_ecosystem_optional_descriptor_binds_package_local_identity() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        "kafka-python",
        dependency_id="stream-kafka",
        optional_extra="kafka",
    )

    assert descriptor.dependency_id == "stream-kafka"
    assert descriptor.distribution == "kafka-python"
    assert descriptor.import_path == "kafka"
    assert descriptor.optional_extra == "kafka"


def test_ecosystem_optional_descriptor_allows_entrypoint_import_override() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        "redis",
        dependency_id="redis-asyncio",
        import_path="redis.asyncio",
        optional_extra="redis",
    )

    assert descriptor.distribution == "redis"
    assert descriptor.import_path == "redis.asyncio"


def test_ecosystem_optional_descriptor_allows_version_track_override() -> None:
    descriptor = ecosystem_optional_dependency_descriptor(
        "httpx",
        dependency_id="httpx-legacy",
        optional_extra="api",
        requirement="httpx>=0.27,<0.28; python_version < '3.8'",
        runtime_version_spec=">=0.27,<0.28",
        selection_rationale="legacy httpx track",
    )

    assert (
        descriptor.latest_supported_version
        == ecosystem_package_record("httpx").latest_supported_version
    )
    assert descriptor.requirement == "httpx>=0.27,<0.28; python_version < '3.8'"
    assert descriptor.runtime_version_spec == ">=0.27,<0.28"
    assert descriptor.selection_rationale == "legacy httpx track"


def test_ecosystem_package_catalog_ids_are_unique() -> None:
    package_ids = ecosystem_package_ids()

    assert len(package_ids) == len(set(package_ids))


def _call_targets(tree: ast.Module) -> list[tuple[ast.Call, str]]:
    """Return every call with its target name resolved through import aliases."""
    imported = {
        alias.asname or alias.name: alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    found: list[tuple[ast.Call, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name):
            target = imported.get(func.id, func.id)
        elif isinstance(func, ast.Attribute):
            target = func.attr
        else:
            target = ""
        found.append((node, target))
    return found


def _called_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return {target for _, target in _call_targets(tree) if target}


def test_optional_package_file_set_and_catalog_surface_are_closed() -> None:
    root = repository_root()
    package_dir = root / "packages/di-effect-core/src/di_effect_core/optional"
    files = sorted(
        path.relative_to(package_dir).as_posix()
        for path in package_dir.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts
    )
    names = sorted(vars(catalog))

    assert files == [
        "__init__.py",
        "_catalog/__init__.py",
        "_catalog/ids.py",
        "_catalog/packages.py",
        "catalog.py",
        "core.py",
        "dependencies.py",
        "frameworks/__init__.py",
        "frameworks/pydantic.py",
        "probes.py",
        "registry.py",
    ]
    assert is_declaration_only_module(package_dir / "__init__.py")
    assert names == [
        "OptionalDependencyDescriptor",
        "_PACKAGES",
        "__builtins__",
        "__cached__",
        "__doc__",
        "__file__",
        "__loader__",
        "__name__",
        "__package__",
        "__spec__",
        "ecosystem_optional_dependency_descriptor",
        "ecosystem_package_ids",
        "ecosystem_package_record",
        "ecosystem_requirement",
        "ecosystem_version_pin",
        "normalize_non_empty_str",
    ]


def test_optional_registry_helpers_normalize_domain_local_records() -> None:
    package = ecosystem_optional_dependency_descriptor(
        "httpx",
        dependency_id="api",
        optional_extra="api",
    )
    api_record = TestNamespace(package=package)
    service_record = TestNamespace(package=None)
    registry = {
        "api": api_record,
        "service": service_record,
    }

    assert registry_ids(registry) == ("api", "service")
    assert package_registry_ids(registry) == ("api",)
    assert registry_record(registry, "api", field="dependency") is api_record
    assert registry_requirement(registry, "api", field="dependency") == package.requirement
    with pytest.raises(ValueError, match="not backed by a Python optional dependency"):
        registry_requirement(registry, "service", field="dependency")
    with pytest.raises(KeyError):
        registry_record(registry, "missing", field="dependency")


def test_package_registries_bind_external_package_facts_through_catalog() -> None:
    root = repository_root()
    registry_paths = (
        root / "packages/di-effect-core/src/di_effect_core/optional/registry.py",
        root / "packages/di-effect-cli/src/di_effect_cli/presentation/registry.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/integrations/registry.py",
        root / "packages/di-effect-data/src/di_effect_data/runtime/integrations/registry.py",
        root / "packages/di-effect-data/src/di_effect_data/quality/integrations/registry.py",
        root
        / "packages/di-effect-governance/src/di_effect_governance/runtime/integrations/registry.py",
        root
        / "packages/di-effect-observability/src/di_effect_observability"
        / "runtime/integrations/registry.py",
        root
        / "packages/di-effect-orchestration/src/di_effect_orchestration"
        / "runtime/integrations/registry.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/registry.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/logging/backends/registry.py",
    )

    for path in registry_paths:
        constructors = {
            name
            for name in _called_names(path)
            if name == "OptionalDependencyDescriptor"
            or name.endswith("_optional_dependency_descriptor")
        }

        assert constructors == {"ecosystem_optional_dependency_descriptor"}, path


def test_package_dependency_modules_reuse_shared_probe_record_model() -> None:
    root = repository_root()
    dependency_paths = (
        root / "packages/di-effect-core/src/di_effect_core/optional/probes.py",
        root / "packages/di-effect-cli/src/di_effect_cli/presentation/dependencies.py",
        root / "packages/di-effect-adapters/src/di_effect_adapters/integrations/dependencies.py",
        root / "packages/di-effect-data/src/di_effect_data/runtime/integrations/dependencies.py",
        root / "packages/di-effect-data/src/di_effect_data/quality/integrations/dependencies.py",
        root
        / "packages/di-effect-governance/src/di_effect_governance"
        / "runtime/integrations/dependencies.py",
        root
        / "packages/di-effect-observability/src/di_effect_observability"
        / "runtime/integrations/dependencies.py",
        root
        / "packages/di-effect-orchestration/src/di_effect_orchestration"
        / "runtime/integrations/dependencies.py",
        root
        / "packages/di-effect-orchestration/src/di_effect_orchestration"
        / "runtime/providers/dependencies.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/dependencies.py",
        root / "packages/di-effect-stdlib/src/di_effect_stdlib/logging/backends/dependencies.py",
    )
    expected_builders = {
        "packages/di-effect-core/src/di_effect_core/optional/probes.py": {
            "build_optional_dependency_probe_mapping"
        },
    }
    expected_keywords = {
        ("packages/di-effect-data/src/di_effect_data/quality/integrations/dependencies.py"): {
            "dependency_id_attr"
        },
        (
            "packages/di-effect-governance/src/di_effect_governance/runtime/integrations/"
            "dependencies.py"
        ): {"dependency_id_attr"},
        (
            "packages/di-effect-orchestration/src/di_effect_orchestration/runtime/integrations/"
            "dependencies.py"
        ): {"dependency_id_attr"},
        (
            "packages/di-effect-orchestration/src/di_effect_orchestration/runtime/providers/"
            "dependencies.py"
        ): {"dependency_id_attr", "package_dependency_attr"},
    }
    default_builders = {"build_optional_dependency_probe_mapping_from_records"}

    for path in dependency_paths:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        relative = path.relative_to(root).as_posix()
        calls = _call_targets(tree)
        classes = [node.name for node in ast.walk(tree) if isinstance(node, ast.ClassDef)]
        builders = {
            target for _, target in calls if target.startswith("build_optional_dependency_probe")
        }
        constructor_calls = {
            target
            for _, target in calls
            if target.endswith(("DependencyProbe", "DependencyDescriptor"))
        }
        builder_keywords = {
            keyword.arg
            for call, target in calls
            if target.startswith("build_optional_dependency_probe")
            for keyword in call.keywords
        }
        probe_imports = {
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
            and node.module == "di_effect_core.optional.dependencies"
            for alias in node.names
            if alias.name == "OptionalDependencyProbe"
        }

        assert classes == [], relative
        assert builders == expected_builders.get(relative, default_builders), relative
        assert constructor_calls == set(), relative
        assert builder_keywords == expected_keywords.get(relative, set()), relative
        assert probe_imports == {"OptionalDependencyProbe"}, relative


def test_optional_dependency_descriptor_builds_lazy_probe() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id="math",
        distribution="math",
        import_path="math",
        latest_supported_version="stdlib",
        min_python="3.6",
        requirement="math",
    )

    probe = build_optional_dependency_probe(descriptor)

    assert probe.require("math") is math


def test_optional_dependency_descriptor_runtime_probe_enforces_requirement_spec() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id="packaging",
        distribution="packaging",
        import_path="packaging",
        latest_supported_version="999.0",
        min_python="3.6",
        requirement="packaging>=999.0",
    )

    probe = build_optional_dependency_probe(descriptor)

    assert optional_dependency_version_spec(descriptor) == ">=999.0"
    with pytest.raises(DependencyError) as excinfo:
        probe.require("packaging")
    assert excinfo.value.context.get("required") == ">=999.0"


def test_optional_dependency_descriptor_builds_probe_record() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id="math-package",
        distribution="math",
        import_path="math",
        latest_supported_version="stdlib",
        min_python="3.6",
        requirement="math",
    )

    probe = build_optional_dependency_probe_record(descriptor, dependency_id="math-feature")

    assert probe.dependency_id == "math-feature"
    assert probe.distribution == "math"
    assert probe.import_path == "math"
    assert probe.optional_dependency.require("math") is math


def test_optional_dependency_probe_mapping_uses_domain_local_ids() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id="math-package",
        distribution="math",
        import_path="math",
        latest_supported_version="stdlib",
        min_python="3.6",
        requirement="math",
    )

    probes = build_optional_dependency_probe_mapping((("math-feature", descriptor),))

    assert tuple(probes) == ("math-feature",)
    assert probes["math-feature"].dependency_id == "math-feature"
