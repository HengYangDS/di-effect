"""Tests for di-effect-text helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_stdlib.text.formatting as text_module

# ============================================================================
# Helpers
# ============================================================================


class FakeOptional:
    def __init__(self, available, module=None):
        self.available = available
        self._module = module

    def require(self, _feature=''):
        if not self.available:
            raise RuntimeError('missing dependency')
        return self._module


# ============================================================================
# Tests
# ============================================================================


def test_to_snake_fallback(monkeypatch):
    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(False))
    assert text_module.to_snake('MyValue') == 'my_value'


def test_to_camel_fallback(monkeypatch):
    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(False))
    assert text_module.to_camel('my_value', upper_first=False) == 'myValue'


def test_humanize_fallback(monkeypatch):
    monkeypatch.setattr(text_module, '_HUMANIZE', FakeOptional(False))
    assert text_module.humanize_number(1000) == '1000'


def test_inflection_usage(monkeypatch):
    class DummyInflection:
        def underscore(self, value):
            return 'underscore:' + value

        def camelize(self, value, uppercase_first_letter=True):
            prefix = 'Camel' if uppercase_first_letter else 'camel'
            return prefix + ':' + value

    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(True, DummyInflection()))
    assert text_module.to_snake('X') == 'underscore:X'
    assert text_module.to_camel('y', upper_first=True) == 'Camel:y'


def test_humanize_usage(monkeypatch):
    class DummyHumanize:
        def intword(self, value):
            return 'human:' + str(value)

    monkeypatch.setattr(text_module, '_HUMANIZE', FakeOptional(True, DummyHumanize()))
    assert text_module.humanize_number(42) == 'human:42'


def test_to_camel_empty(monkeypatch):
    monkeypatch.setattr(text_module, '_INFLECTION', FakeOptional(False))
    assert text_module.to_camel('', upper_first=True) == ''
