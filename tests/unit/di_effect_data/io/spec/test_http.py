"""Tests for HTTP IO specs."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.io.spec.http import api_source

# ============================================================================
# Tests
# ============================================================================


def test_api_source_sets_url() -> None:
    metadata = api_source("https://api.example.com/orders", fmt="json", params={"limit": 10})
    assert metadata == {
        "source.type": "api",
        "source.url": "https://api.example.com/orders",
        "source.format": "json",
        "source.params": {"limit": 10},
    }


def test_api_source_helpers_cover_optional_paths() -> None:
    metadata = api_source("https://api.example.com/orders", fmt="TEXT", params={"limit": 5})
    assert metadata == {
        "source.type": "api",
        "source.url": "https://api.example.com/orders",
        "source.format": "text",
        "source.params": {"limit": 5},
    }
