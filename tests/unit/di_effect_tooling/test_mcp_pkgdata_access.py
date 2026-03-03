"""Tests for di_effect_tooling.mcp.runtime.pkgdata_access."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.mcp.runtime.pkgdata_access import read_mcp_pkgdata_text

# ============================================================================
# Tests
# ============================================================================


def test_read_mcp_pkgdata_text_reads_existing_resource():
    content = read_mcp_pkgdata_text(
        'mcp.json',
        required=True,
        missing_prefix='Missing MCP template resource',
    )
    assert isinstance(content, str)
    assert '"mcpServers"' in content


def test_read_mcp_pkgdata_text_returns_none_for_optional_missing():
    content = read_mcp_pkgdata_text(
        'definitely-missing-resource.json',
        required=False,
        missing_prefix='Missing MCP template resource',
    )
    assert content is None


def test_read_mcp_pkgdata_text_raises_for_required_missing():
    with pytest.raises(FileNotFoundError, match='Missing MCP runtime resource'):
        read_mcp_pkgdata_text(
            'definitely-missing-resource.toml',
            required=True,
            missing_prefix='Missing MCP runtime resource',
        )
