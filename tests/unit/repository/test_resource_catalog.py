"""Tests binding the tracked resource registry and lock to the resource packs."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_cli.resources.catalog.generation import defaults
from di_effect_cli.resources.catalog.generation.control import RegistryRequest
from di_effect_cli.resources.catalog.generation.control import run_registry
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_tracked_registry_and_lock_are_what_the_generator_writes(
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The generator owns both files, layout included: Prettier ignores them, and this
    # comparison is what keeps a changed pack file from leaving them stale.
    request = RegistryRequest(
        packs_root=str(defaults.DEFAULT_PACKS_ROOT),
        registry=str(defaults.DEFAULT_REGISTRY_PATH),
        lock=str(defaults.DEFAULT_LOCK_PATH),
        release=defaults.DEFAULT_RELEASE,
        check=True,
    )

    exit_code = run_registry(repository_root(), request)

    assert capsys.readouterr().out == "Resource registry check passed.\n"
    assert exit_code == 0
