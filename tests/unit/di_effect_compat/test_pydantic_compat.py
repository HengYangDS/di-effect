"""Tests for pydantic compat helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_compat import pydantic as compat

# ============================================================================
# Tests
# ============================================================================


def test_resolve_model_validator_prefers_model_validate():
    class DummyModel:
        @classmethod
        def model_validate(cls, data):
            return dict(data)

        @classmethod
        def parse_obj(cls, data):
            return {'fallback': dict(data)}

    version, validator = compat.resolve_model_validator(DummyModel)
    assert version == 'v2'
    assert validator({'x': 1}) == {'x': 1}


def test_resolve_model_validator_parse_obj():
    class DummyModel:
        @classmethod
        def parse_obj(cls, data):
            return dict(data)

    version, validator = compat.resolve_model_validator(DummyModel)
    assert version == 'v1'
    assert validator({'x': 2}) == {'x': 2}


def test_resolve_model_validator_missing():
    class DummyModel:
        pass

    with pytest.raises(AttributeError):
        compat.resolve_model_validator(DummyModel)


def test_normalize_pydantic_errors():
    class DummyError(Exception):
        def errors(self):
            return [{'loc': ('x',), 'msg': 'bad', 'type': 'value_error'}]

    errors = compat.normalize_pydantic_errors(DummyError('bad'))
    assert errors
    assert errors[0]['msg'] == 'bad'


def test_normalize_pydantic_errors_fallback():
    class DummyError(Exception):
        def errors(self):
            raise RuntimeError('boom')

    errors = compat.normalize_pydantic_errors(DummyError('bad'))
    assert errors == ()


def test_resolve_pydantic_error_type():
    class DummyPydantic:
        class ValidationError(Exception):
            pass

    assert compat.resolve_pydantic_error(DummyPydantic) is DummyPydantic.ValidationError
