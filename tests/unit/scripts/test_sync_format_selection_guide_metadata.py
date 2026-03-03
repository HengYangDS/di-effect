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
