"""Tests for metadata registry key definitions."""

# ============================================================================
# Tests
# ============================================================================


def test_is_valid_metadata_key() -> None:
    from di_effect_data.metadata.registry.definitions.keys import is_valid_metadata_key

    assert not is_valid_metadata_key('')
    assert not is_valid_metadata_key(None)  # type: ignore[arg-type]
    assert is_valid_metadata_key('policy.retry')
    assert is_valid_metadata_key('quality.sla.max')
    assert not is_valid_metadata_key('Policy.retry')
    assert not is_valid_metadata_key('policy')
    assert not is_valid_metadata_key('policy..retry')
    assert not is_valid_metadata_key('.policy.retry')
    assert not is_valid_metadata_key('policy.retry.')
