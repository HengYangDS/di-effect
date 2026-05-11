"""Tests for metadata validation type rules."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_data.metadata.registry.definitions.keys import RegistryKey
from di_effect_data.metadata.validation.types import validate_value_type

# ============================================================================
# Tests
# ============================================================================


def test_validate_value_type_unsupported() -> None:
    bad_key = RegistryKey(
        key='custom.key',
        scope='pipeline',
        type='custom',
        purpose='x',
        example='y',
    )
    message = validate_value_type('custom.key', 'value', bad_key)
    assert 'unsupported type' in message
