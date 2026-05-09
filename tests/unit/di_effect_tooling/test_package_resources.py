"""Tests for di_effect_tooling.package_resources."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_tooling.package_resources import read_package_resource_text
from di_effect_tooling.package_resources import render_package_resource_id

# ============================================================================
# Tests
# ============================================================================


def test_render_package_resource_id_uses_package_colon_path() -> None:
    assert render_package_resource_id('di_effect_tooling', ('pkgdata', 'mcp', 'mcp.json')) == (
        'di_effect_tooling:pkgdata/mcp/mcp.json'
    )


def test_read_package_resource_text_reads_existing_resource() -> None:
    content = read_package_resource_text(
        'di_effect_tooling',
        ('pkgdata', 'mcp', 'mcp.json'),
        required=True,
        missing_prefix='Missing resource',
    )

    assert isinstance(content, str)
    assert '"mcpServers"' in content


def test_read_package_resource_text_returns_none_for_optional_missing() -> None:
    content = read_package_resource_text(
        'di_effect_tooling',
        ('pkgdata', 'mcp', 'missing.json'),
        required=False,
        missing_prefix='Missing resource',
    )

    assert content is None


def test_read_package_resource_text_raises_with_custom_target_for_required_missing() -> None:
    with pytest.raises(FileNotFoundError, match='Missing resource: runtime.toml'):
        read_package_resource_text(
            'di_effect_tooling',
            ('pkgdata', 'mcp', 'missing.toml'),
            required=True,
            missing_prefix='Missing resource',
            missing_target='runtime.toml',
        )
