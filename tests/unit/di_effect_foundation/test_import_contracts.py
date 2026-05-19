"""Tests for foundation import contracts."""

# ============================================================================
# Imports
# ============================================================================

import importlib.metadata as metadata
import importlib.resources as resources
import tomllib
import zoneinfo
from functools import cache
from functools import cached_property
from functools import singledispatchmethod

import di_effect_foundation.packaging.distribution as distribution_module
import di_effect_foundation.packaging.resources as resources_module
import di_effect_foundation.packaging.toml as toml_module
import di_effect_foundation.runtime.cache as cache_module
import di_effect_foundation.runtime.dispatch as dispatch_module
import di_effect_foundation.stdlib.zoneinfo as zoneinfo_module

# ============================================================================
# Tests
# ============================================================================


def test_foundation_imports_bind_stdlib_surfaces() -> None:
    assert cache_module.cache is cache
    assert cache_module.cached_property is cached_property
    assert dispatch_module.singledispatchmethod is singledispatchmethod
    assert distribution_module.metadata is metadata
    assert distribution_module.entry_points is metadata.entry_points
    assert distribution_module.PackageNotFoundError is metadata.PackageNotFoundError
    assert resources_module.resources is resources
    assert resources_module.files is resources.files
    assert toml_module.tomllib is tomllib
    assert zoneinfo_module.ZoneInfo is zoneinfo.ZoneInfo
    assert zoneinfo_module.available_timezones is zoneinfo.available_timezones
