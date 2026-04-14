"""Tests for validator adapters."""

# ============================================================================
# Imports
# ============================================================================

import types

import pytest

import di_effect_stdlib.validators.adapters as adapters_module

# ============================================================================
# Tests
# ============================================================================


def test_validate_pydantic_missing_dependency(monkeypatch):
    class Missing:
        available = False

        def require(self, _feature):
            raise RuntimeError('missing')

    monkeypatch.setattr(adapters_module, '_PYDANTIC', Missing())
    with pytest.raises(RuntimeError):
        adapters_module.validate_pydantic(object, {'x': 1})


def test_validate_pydantic_success(monkeypatch):
    class DummyModel:
        @classmethod
        def parse_obj(cls, data):
            return dict(data)

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC', stub)
    result = adapters_module.validate_pydantic(DummyModel, {'x': 1})
    assert result.is_success()
    assert result.value['x'] == 1


def test_validate_pydantic_failure(monkeypatch):
    class DummyError(RuntimeError):
        def errors(self):
            return [{'loc': ('x',), 'msg': 'bad', 'type': 'value_error'}]

    class DummyModel:
        @classmethod
        def parse_obj(cls, _data):
            raise DummyError('bad')

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC', stub)
    result = adapters_module.validate_pydantic(DummyModel, {'x': 1})
    assert result.is_failure()
    assert result.error.issues[0].message == 'bad'


def test_validate_pydantic2_missing_dependency(monkeypatch):
    class Missing:
        available = False

        def require(self, _feature):
            raise RuntimeError('missing')

    monkeypatch.setattr(adapters_module, '_PYDANTIC_V2', Missing())
    with pytest.raises(RuntimeError):
        adapters_module.validate_pydantic2(object, {'x': 1})


def test_validate_pydantic2_success(monkeypatch):
    class DummyModel:
        @classmethod
        def model_validate(cls, data):
            return dict(data)

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC_V2', stub)
    result = adapters_module.validate_pydantic2(DummyModel, {'x': 2})
    assert result.is_success()
    assert result.value['x'] == 2


def test_validate_pydantic2_failure(monkeypatch):
    class DummyError(RuntimeError):
        def errors(self):
            return [{'loc': ('x',), 'msg': 'bad', 'type': 'value_error'}]

    class DummyModel:
        @classmethod
        def model_validate(cls, _data):
            raise DummyError('bad')

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC_V2', stub)
    result = adapters_module.validate_pydantic2(DummyModel, {'x': 2})
    assert result.is_failure()
    assert result.error.issues[0].message == 'bad'


def test_validate_pydantic_any_missing_dependency(monkeypatch):
    class Missing:
        available = False

        def require(self, _feature):
            raise RuntimeError('missing')

    monkeypatch.setattr(adapters_module, '_PYDANTIC_ANY', Missing())
    with pytest.raises(RuntimeError):
        adapters_module.validate_pydantic_any(object, {'x': 1})


def test_validate_pydantic_any_prefers_model_validate(monkeypatch):
    class DummyModel:
        @classmethod
        def model_validate(cls, data):
            return dict(data)

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC_ANY', stub)
    result = adapters_module.validate_pydantic_any(DummyModel, {'x': 3})
    assert result.is_success()
    assert result.value['x'] == 3


def test_validate_pydantic_any_falls_back_to_parse_obj(monkeypatch):
    class DummyModel:
        @classmethod
        def parse_obj(cls, data):
            return dict(data)

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC_ANY', stub)
    result = adapters_module.validate_pydantic_any(DummyModel, {'x': 4})
    assert result.is_success()
    assert result.value['x'] == 4


def test_validate_pydantic_any_rejects_unknown_model(monkeypatch):
    class DummyModel:
        pass

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_PYDANTIC_ANY', stub)
    with pytest.raises(AttributeError):
        adapters_module.validate_pydantic_any(DummyModel, {'x': 5})


def test_report_from_pydantic2_error_fallback():
    class DummyError(Exception):
        def errors(self):
            raise RuntimeError('boom')

    report = adapters_module.report_from_pydantic2_error(DummyError('oops'))
    assert report.ok is False


def test_report_from_pydantic_error_fallback():
    class DummyError(Exception):
        def errors(self):
            raise RuntimeError('boom')

    report = adapters_module.report_from_pydantic_error(DummyError('oops'))
    assert report.ok is False


def test_report_from_pydantic_error_no_errors():
    class DummyError(Exception):
        pass

    report = adapters_module.report_from_pydantic_error(DummyError('oops'))
    assert report.ok is False


def test_validate_marshmallow_missing_dependency(monkeypatch):
    class Missing:
        available = False

        def require(self, _feature):
            raise RuntimeError('missing')

    monkeypatch.setattr(adapters_module, '_MARSHMALLOW', Missing())
    with pytest.raises(RuntimeError):
        adapters_module.validate_marshmallow(object(), {'x': 1})


def test_validate_marshmallow_success(monkeypatch):
    class DummySchema:
        def load(self, data):
            return dict(data)

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_MARSHMALLOW', stub)
    result = adapters_module.validate_marshmallow(DummySchema(), {'x': 2})
    assert result.is_success()
    assert result.value['x'] == 2


def test_validate_marshmallow_failure(monkeypatch):
    class DummyError(RuntimeError):
        def __init__(self):
            super().__init__('bad')
            self.messages = {'x': ['bad']}

    class DummySchema:
        def load(self, _data):
            raise DummyError

    stub = types.SimpleNamespace(available=True)
    stub.require = lambda _feature: stub
    monkeypatch.setattr(adapters_module, '_MARSHMALLOW', stub)
    result = adapters_module.validate_marshmallow(DummySchema(), {'x': 2})
    assert result.is_failure()
    assert result.error.issues[0].message == 'bad'


def test_report_from_marshmallow_error_fallback():
    class DummyError(Exception):
        pass

    report = adapters_module.report_from_marshmallow_error(DummyError('oops'))
    assert report.ok is False


def test_report_from_marshmallow_error_nested_mapping():
    class DummyError(Exception):
        def __init__(self):
            super().__init__('bad')
            self.messages = {'x': [{'y': 'z'}]}

    report = adapters_module.report_from_marshmallow_error(DummyError())
    assert report.ok is False
