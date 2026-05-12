"""Extended tests for optional dependency loader."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import math
import threading
from typing import NoReturn

import pytest
from packaging.version import Version

from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.dependencies import OptionalDependencyDescriptor
from di_effect_core.optional.dependencies import build_optional_dependency_probe
from di_effect_core.optional.dependencies import build_optional_dependency_probe_mapping
from di_effect_core.optional.dependencies import build_optional_dependency_probe_record
from di_effect_core.optional.dependencies import optional_dependency_version_spec
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================

optional_module = importlib.import_module('di_effect_core.optional.core')

# ============================================================================
# Tests
# ============================================================================


def test_optional_available_module() -> None:
    opt = optional_module.optional('json')
    assert opt.available is True
    assert opt.require() is opt.require()
    assert opt.version is None or isinstance(opt.version, str)


def test_optional_missing_module() -> None:
    opt = optional_module.optional('missing_package_12345')
    assert opt.available is False
    with pytest.raises(DependencyError):
        opt.require()
    with pytest.raises(DependencyError):
        _ = opt.attribute  # type: ignore[attr-defined]


def test_optional_missing_module_includes_import_path() -> None:
    opt = optional_module.optional('missing_package_67890', import_path='missing.pkg.path')
    with pytest.raises(DependencyError) as exc:
        opt.require()
    assert exc.value.context.get('import_path') == 'missing.pkg.path'


def test_optional_context_manager_and_feature_error() -> None:
    opt = optional_module.optional('json')
    with opt as module:
        import json

        assert module is json

    missing = optional_module.optional('missing_package_54321')
    with pytest.raises(DependencyError) as exc:
        missing.require('feature-x')
    assert exc.value.context.get('feature') == 'feature-x'


def test_optional_version_mismatch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(optional_module, '_get_version', lambda _name: Version('0.0.1'))
    opt = optional_module.optional('json', '>=99.0', import_path='json')
    assert opt.available is False
    with pytest.raises(DependencyError):
        opt.require()
    assert 'version_mismatch' in repr(opt)


def test_parse_spec_invalid() -> None:
    assert optional_module._parse_spec('invalid[') is None


def test_optional_available_override() -> None:
    stub = TestNamespace(available=False)
    assert optional_module.optional_available(stub, override=True) is True
    assert optional_module.optional_available(stub, override=False) is False


def test_optional_available_fallback() -> None:
    stub = TestNamespace(available=True)
    assert optional_module.optional_available(stub) is True


def test_require_optional_uses_module_override() -> None:
    module = object()
    opt = optional_module.optional('json')
    assert (
        optional_module.require_optional(opt, feature='demo', label='json', module=module) is module
    )


def test_optional_dependency_descriptor_builds_lazy_probe() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id='math',
        distribution='math',
        import_path='math',
        latest_supported_version='stdlib',
        min_python='3.6',
        requirement='math',
    )

    probe = build_optional_dependency_probe(descriptor)

    assert probe.require('math') is math


def test_optional_dependency_descriptor_runtime_probe_enforces_requirement_spec() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id='packaging',
        distribution='packaging',
        import_path='packaging',
        latest_supported_version='999.0',
        min_python='3.6',
        requirement='packaging>=999.0',
    )

    probe = build_optional_dependency_probe(descriptor)

    assert optional_dependency_version_spec(descriptor) == '>=999.0'
    with pytest.raises(DependencyError) as excinfo:
        probe.require('packaging')
    assert excinfo.value.context.get('required') == '>=999.0'


def test_optional_dependency_descriptor_builds_probe_record() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id='math-package',
        distribution='math',
        import_path='math',
        latest_supported_version='stdlib',
        min_python='3.6',
        requirement='math',
    )

    probe = build_optional_dependency_probe_record(descriptor, dependency_id='math-feature')

    assert probe.dependency_id == 'math-feature'
    assert probe.distribution == 'math'
    assert probe.import_path == 'math'
    assert probe.optional_dependency.require('math') is math


def test_optional_dependency_probe_mapping_uses_domain_local_ids() -> None:
    descriptor = OptionalDependencyDescriptor(
        dependency_id='math-package',
        distribution='math',
        import_path='math',
        latest_supported_version='stdlib',
        min_python='3.6',
        requirement='math',
    )

    probes = build_optional_dependency_probe_mapping((('math-feature', descriptor),))

    assert tuple(probes) == ('math-feature',)
    assert probes['math-feature'].dependency_id == 'math-feature'


def test_require_optional_passthrough_dependency_error() -> None:
    class FakeOptional:
        def require(self, _feature: object = '') -> NoReturn:
            raise DependencyError('missing')

    with pytest.raises(DependencyError):
        optional_module.require_optional(FakeOptional(), feature='demo', label='fake')


def test_require_optional_wraps_unknown_error() -> None:
    class FakeOptional:
        def require(self, _feature: object = '') -> NoReturn:
            raise RuntimeError('boom')

    with pytest.raises(DependencyError) as excinfo:
        optional_module.require_optional(FakeOptional(), feature='demo', label='fake')
    assert 'Failed to import fake' in excinfo.value.message


def test_require_callable_returns_callable() -> None:
    func = optional_module.require_callable(lambda value: value, message='missing callable')
    assert func('ok') == 'ok'


def test_require_callable_raises_attribute_error() -> None:
    with pytest.raises(AttributeError) as excinfo:
        optional_module.require_callable(None, message='missing callable')
    assert 'missing callable' in str(excinfo.value)


def test_missing_object_behavior() -> None:
    err = DependencyError('nope')
    missing = optional_module._Missing(err)
    assert bool(missing) is False
    assert 'Missing' in repr(missing)
    with pytest.raises(DependencyError):
        _ = missing.foo
    with pytest.raises(DependencyError):
        missing()


def test_optional_factory_resolved_and_error_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_make_proxy(factory: object, state: object) -> object:
        captured['factory'] = factory
        captured['state'] = state
        return factory

    monkeypatch.setattr(optional_module, '_make_proxy', fake_make_proxy)
    monkeypatch.setattr(
        optional_module.importlib,
        'import_module',
        lambda _name: (_ for _ in ()).throw(RuntimeError('boom')),
    )

    factory = optional_module.optional('broken_pkg', import_path='broken_pkg')
    result = factory()
    state = captured['state']
    assert state.status == 'error'
    assert state.resolved is True
    assert state.import_done.is_set()
    assert isinstance(result, optional_module._Missing)
    assert isinstance(factory(), optional_module._Missing)


def test_optional_factory_resolved_inside_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_make_proxy(factory: object, state: object) -> object:
        captured['factory'] = factory
        captured['state'] = state
        return factory

    monkeypatch.setattr(optional_module, '_make_proxy', fake_make_proxy)
    monkeypatch.setattr(optional_module.importlib, 'import_module', lambda _name: object())

    factory = optional_module.optional('json')
    state = captured['state']

    class FakeLock:
        def __enter__(self) -> object:
            state.resolved = True
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    state.lock = FakeLock()
    state.available = True
    state.module = object()
    assert factory() is state.module


def test_optional_factory_waits_for_import(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = {}

    def fake_make_proxy(factory: object, state: object) -> object:
        captured['factory'] = factory
        captured['state'] = state
        return factory

    monkeypatch.setattr(optional_module, '_make_proxy', fake_make_proxy)
    monkeypatch.setattr(optional_module.importlib, 'import_module', lambda _name: object())

    factory = optional_module.optional('json')
    state = captured['state']
    event = threading.Event()
    event.set()

    class FakeLock:
        def __enter__(self) -> object:
            state.importing = True
            return self

        def __exit__(self, *_args: object) -> object:
            return None

    state.lock = FakeLock()
    state.import_done = event
    state.available = True
    state.module = object()
    assert factory() is state.module


def test_optional_on_resolve_swallow_errors() -> None:
    calls = []

    def on_resolve(event: object) -> NoReturn:
        calls.append(event.status)
        raise ValueError('boom')

    opt = optional_module.optional('json', on_resolve=on_resolve)
    assert opt.available is True
    assert calls


def test_optional_repr_lazy_and_available() -> None:
    opt = optional_module.optional('json')
    assert '[lazy]' in repr(opt)
    _ = opt.available
    assert '[available]' in repr(opt)


def test_optional_repr_missing_and_version_spec(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(optional_module, '_get_version', lambda _name: Version('1.0.0'))
    opt = optional_module.optional('json', '>=99.0', import_path='json')
    _ = opt.available
    text = repr(opt)
    assert '[version_mismatch]' in text
    assert '>=99.0' in text
    assert 'v1.0.0' in text

    missing = optional_module.optional('missing_pkg_repr')
    _ = missing.available
    assert '[missing]' in repr(missing)
