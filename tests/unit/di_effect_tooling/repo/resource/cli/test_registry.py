"""Tests for the package-owned resource registry CLI."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.resource.cli.registry as module

# ============================================================================
# Tests
# ============================================================================


def test_registry_cli_uses_packaged_resource_registry_runner() -> None:
    assert module.run_registry.__module__ == (
        'di_effect_tooling.repo.resource.catalog.generation.control'
    )
    assert not hasattr(module, '_run')
