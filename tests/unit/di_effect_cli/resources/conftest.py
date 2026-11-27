"""Shared fixtures for resource package tests."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_cli.resources.governance import RESOURCE_RULES_ENV
from di_effect_cli.resources.governance import RESOURCE_RULES_PATH
from di_effect_cli.resources.governance import ResourceRules
from di_effect_cli.resources.governance import load_resource_rules

# ============================================================================
# Fixtures
# ============================================================================


@pytest.fixture
def published_rules(monkeypatch: pytest.MonkeyPatch, pytestconfig: pytest.Config) -> ResourceRules:
    """Bind the published resource rules for isolated roots and return them."""
    monkeypatch.setenv(RESOURCE_RULES_ENV, str(pytestconfig.rootpath / RESOURCE_RULES_PATH))
    return load_resource_rules(pytestconfig.rootpath)
