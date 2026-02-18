"""Tests for observability label helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_core.keys.core import TypeKey
from di_effect_core.events.labels import comp_label
from di_effect_core.events.labels import dep_label

# ============================================================================
# Tests
# ============================================================================


def test_dep_label_uses_key_display_and_fallback():
    class Example:
        pass

    assert 'Example' in dep_label(TypeKey(Example))

    class Broken:
        pass

    instance = Broken()
    assert dep_label(instance) == str(instance)


def test_comp_label_prefers_wrapped_fn_and_fallback():
    class Wrapper:
        def __init__(self):
            self._fn = lambda: None

    assert comp_label(Wrapper()) == '<lambda>'

    class Plain:
        pass

    plain = Plain()
    assert comp_label(plain) == 'Plain'
