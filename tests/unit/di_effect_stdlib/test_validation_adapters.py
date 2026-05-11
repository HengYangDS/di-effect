"""Tests for stdlib validation adapters."""

# ============================================================================
# Imports
# ============================================================================

from typing import NoReturn

import pytest

import di_effect_stdlib.interop.validation as validation_module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_validate_pydantic_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class Missing:
        available = False

        def require(self, _feature: object) -> NoReturn:
            raise RuntimeError('missing')

    monkeypatch.setattr(validation_module, '_PYDANTIC', Missing())
    with pytest.raises(RuntimeError):
        validation_module.validate_pydantic(object, {'x': 1})


def test_validate_pydantic_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        @classmethod
        def parse_obj(cls, data: object) -> object:
            return dict(data)

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC', stub)
    result = validation_module.validate_pydantic(DummyModel, {'x': 1})
    assert result.is_success()
    assert result.value['x'] == 1


def test_validate_pydantic_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyError(RuntimeError):
        def errors(self) -> object:
            return [{'loc': ('x',), 'msg': 'bad', 'type': 'value_error'}]

    class DummyModel:
        @classmethod
        def parse_obj(cls, _data: object) -> NoReturn:
            raise DummyError('bad')

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC', stub)
    result = validation_module.validate_pydantic(DummyModel, {'x': 1})
    assert result.is_failure()
    assert result.error.issues[0].message == 'bad'


def test_validate_pydantic2_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class Missing:
        available = False

        def require(self, _feature: object) -> NoReturn:
            raise RuntimeError('missing')

    monkeypatch.setattr(validation_module, '_PYDANTIC_V2', Missing())
    with pytest.raises(RuntimeError):
        validation_module.validate_pydantic2(object, {'x': 1})


def test_validate_pydantic2_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        @classmethod
        def model_validate(cls, data: object) -> object:
            return dict(data)

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC_V2', stub)
    result = validation_module.validate_pydantic2(DummyModel, {'x': 2})
    assert result.is_success()
    assert result.value['x'] == 2


def test_validate_pydantic2_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyError(RuntimeError):
        def errors(self) -> object:
            return [{'loc': ('x',), 'msg': 'bad', 'type': 'value_error'}]

    class DummyModel:
        @classmethod
        def model_validate(cls, _data: object) -> NoReturn:
            raise DummyError('bad')

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC_V2', stub)
    result = validation_module.validate_pydantic2(DummyModel, {'x': 2})
    assert result.is_failure()
    assert result.error.issues[0].message == 'bad'


def test_validate_pydantic_any_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class Missing:
        available = False

        def require(self, _feature: object) -> NoReturn:
            raise RuntimeError('missing')

    monkeypatch.setattr(validation_module, '_PYDANTIC_ANY', Missing())
    with pytest.raises(RuntimeError):
        validation_module.validate_pydantic_any(object, {'x': 1})


def test_validate_pydantic_any_prefers_model_validate(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        @classmethod
        def model_validate(cls, data: object) -> object:
            return dict(data)

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC_ANY', stub)
    result = validation_module.validate_pydantic_any(DummyModel, {'x': 3})
    assert result.is_success()
    assert result.value['x'] == 3


def test_validate_pydantic_any_falls_back_to_parse_obj(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        @classmethod
        def parse_obj(cls, data: object) -> object:
            return dict(data)

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC_ANY', stub)
    result = validation_module.validate_pydantic_any(DummyModel, {'x': 4})
    assert result.is_success()
    assert result.value['x'] == 4


def test_validate_pydantic_any_rejects_unknown_model(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyModel:
        pass

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_PYDANTIC_ANY', stub)
    with pytest.raises(AttributeError):
        validation_module.validate_pydantic_any(DummyModel, {'x': 5})


def test_report_from_pydantic2_error_fallback() -> None:
    class DummyError(Exception):
        def errors(self) -> NoReturn:
            raise RuntimeError('boom')

    report = validation_module.report_from_pydantic2_error(DummyError('oops'))
    assert report.ok is False


def test_report_from_pydantic_error_fallback() -> None:
    class DummyError(Exception):
        def errors(self) -> NoReturn:
            raise RuntimeError('boom')

    report = validation_module.report_from_pydantic_error(DummyError('oops'))
    assert report.ok is False


def test_report_from_pydantic_error_no_errors() -> None:
    class DummyError(Exception):
        pass

    report = validation_module.report_from_pydantic_error(DummyError('oops'))
    assert report.ok is False


def test_validate_marshmallow_missing_dependency(monkeypatch: pytest.MonkeyPatch) -> None:
    class Missing:
        available = False

        def require(self, _feature: object) -> NoReturn:
            raise RuntimeError('missing')

    monkeypatch.setattr(validation_module, '_MARSHMALLOW', Missing())
    with pytest.raises(RuntimeError):
        validation_module.validate_marshmallow(object(), {'x': 1})


def test_validate_marshmallow_success(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummySchema:
        def load(self, data: object) -> object:
            return dict(data)

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_MARSHMALLOW', stub)
    result = validation_module.validate_marshmallow(DummySchema(), {'x': 2})
    assert result.is_success()
    assert result.value['x'] == 2


def test_validate_marshmallow_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyError(RuntimeError):
        def __init__(self) -> None:
            super().__init__('bad')
            self.messages = {'x': ['bad']}

    class DummySchema:
        def load(self, _data: object) -> NoReturn:
            raise DummyError

    stub = TestNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(validation_module, '_MARSHMALLOW', stub)
    result = validation_module.validate_marshmallow(DummySchema(), {'x': 2})
    assert result.is_failure()
    assert result.error.issues[0].message == 'bad'


def test_report_from_marshmallow_error_fallback() -> None:
    class DummyError(Exception):
        pass

    report = validation_module.report_from_marshmallow_error(DummyError('oops'))
    assert report.ok is False


def test_report_from_marshmallow_error_nested_mapping() -> None:
    class DummyError(Exception):
        def __init__(self) -> None:
            super().__init__('bad')
            self.messages = {'x': [{'y': 'z'}]}

    report = validation_module.report_from_marshmallow_error(DummyError())
    assert report.ok is False
