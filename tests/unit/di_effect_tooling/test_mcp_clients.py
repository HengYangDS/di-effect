"""Tests for di_effect_tooling.mcp.runtime.clients."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.mcp.runtime.clients import available_client_names
from di_effect_tooling.mcp.runtime.clients import resolve_clients

# ============================================================================
# Tests
# ============================================================================


def test_available_client_names_contains_expected_defaults():
    names = available_client_names()
    assert names == ['ai', 'junie']


def test_resolve_clients_deduplicates_selection_order():
    clients = resolve_clients('ai,ai,junie', strict=True)
    assert [item['key'] for item in clients] == ['ai', 'junie']


def test_resolve_clients_raises_on_unknown_when_strict():
    with pytest.raises(ValueError, match='Unknown MCP clients'):
        resolve_clients('ai,unknown', strict=True)
