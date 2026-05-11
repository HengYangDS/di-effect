"""Tests for metadata composition helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.metadata.merge import merge_metadata

# ============================================================================
# Tests
# ============================================================================


def test_merge_metadata_precedence() -> None:
    defaults = {'cache.ttl_s': 10, 'quality.checks': ['row_count']}
    pipeline_meta = {'quality.checks': ['schema'], 'catalog.name': 'orders'}
    step_meta = {'cache.ttl_s': 30}
    merged = merge_metadata(pipeline_meta, step_meta, defaults=defaults)
    assert merged['cache.ttl_s'] == 30
    assert merged['quality.checks'] == ['schema']
    assert merged['catalog.name'] == 'orders'


def test_merge_metadata_handles_none_inputs() -> None:
    merged = merge_metadata(None, None, defaults={'cache.ttl_s': 10})
    assert merged['cache.ttl_s'] == 10
    merged_no_defaults = merge_metadata({'cache.ttl_s': 20}, None)
    assert merged_no_defaults['cache.ttl_s'] == 20
