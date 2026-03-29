"""Regression tests for sync_format_selection_guide metadata coverage."""

# ============================================================================
# Imports
# ============================================================================

from scripts.sync import sync_format_selection_guide

# ============================================================================
# Tests
# ============================================================================


def test_ensure_metadata_covers_json_allowlist():
    """Ensure FILE_METADATA/PREFIX_METADATA stay aligned with JSON allowlists."""
    sync_format_selection_guide._ensure_metadata()  # noqa: SLF001


def test_format_table_links_concrete_paths_only():
    """Concrete file entries should be clickable while wildcard prefixes stay literal."""
    rows = sync_format_selection_guide._format_table()  # noqa: SLF001

    assert (
        '| [`.ai/mcp/mcp.json`](../../../.ai/mcp/mcp.json) | file | Tool-bound | '
        'Local MCP client configuration. |'
    ) in rows
    assert '| `resources/schema/*.json` | prefix | Schema | JSON schemas. |' in rows
