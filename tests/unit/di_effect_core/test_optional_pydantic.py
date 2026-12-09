"""Tests for di_effect_core.optional.frameworks.pydantic."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

from di_effect_core.optional.frameworks.pydantic import normalize_pydantic_errors
from di_effect_core.optional.frameworks.pydantic import resolve_model_validator
from di_effect_core.optional.frameworks.pydantic import resolve_pydantic_error

# ============================================================================
# Tests
# ============================================================================


def test_resolve_model_validator_prefers_model_validate() -> None:
    class DummyModel:
        @classmethod
        def model_validate(cls, data: object) -> object:
            return {"validated": dict(data)}

        @classmethod
        def parse_obj(cls, data: object) -> object:
            return {"fallback": dict(data)}

    version, validator = resolve_model_validator(DummyModel)
    assert version == "pydantic"
    assert validator({"x": 1}) == {"validated": {"x": 1}}


def test_resolve_model_validator_rejects_parse_obj_only_model() -> None:
    class DummyModel:
        @classmethod
        def parse_obj(cls, data: object) -> object:
            return dict(data)

    with pytest.raises(AttributeError, match="model_validate"):
        resolve_model_validator(DummyModel)


def test_resolve_model_validator_missing() -> None:
    class DummyModel:
        pass

    with pytest.raises(AttributeError):
        resolve_model_validator(DummyModel)


def test_normalize_pydantic_errors() -> None:
    class DummyError(Exception):
        def errors(self) -> object:
            return [{"loc": ("x",), "msg": "bad", "type": "value_error"}]

    errors = normalize_pydantic_errors(DummyError("bad"))
    assert errors
    assert errors[0]["msg"] == "bad"


def test_normalize_pydantic_errors_fallback() -> None:
    class DummyError(Exception):
        def errors(self) -> NoReturn:
            raise RuntimeError("boom")

    errors = normalize_pydantic_errors(DummyError("bad"))
    assert errors == ()


def test_resolve_pydantic_error_type() -> None:
    class DummyPydantic:
        class ValidationError(Exception):
            pass

    assert resolve_pydantic_error(DummyPydantic) is DummyPydantic.ValidationError
