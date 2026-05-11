"""Coverage reload tests for core modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import importlib.util

# ============================================================================
# Private Helpers
# ============================================================================


def _load_module(path: object, name: object) -> object:
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


# ============================================================================
# Tests
# ============================================================================


def test_core_package_reload() -> None:
    import di_effect_core as core_pkg
    import di_effect_core.collections as collections_pkg
    import di_effect_core.config as config_pkg
    import di_effect_core.diagnostics as diagnostics_pkg
    import di_effect_core.exceptions as exceptions_pkg

    for module in (core_pkg, collections_pkg, config_pkg, exceptions_pkg):
        reloaded = importlib.reload(module)
        assert '__all__' not in vars(reloaded)

    reloaded_diag = importlib.reload(diagnostics_pkg)
    assert reloaded_diag.__all__ == ['DiagnosticsReport']


def test_core_constants_reload() -> None:
    import di_effect_core.constants as core_constants

    core_constants = importlib.reload(core_constants)
    assert core_constants.DEFAULT_ENCODING == 'utf-8'
    assert core_constants.DEFAULT_MAX_COLLECTION_SIZE > 0
    assert core_constants.DEFAULT_MAX_RECURSION_DEPTH > 0
    assert core_constants.JSON_MAX_SIZE > 0
    assert core_constants.MAX_DELIMITER_LENGTH > 0
    assert core_constants.MAX_RESOLUTION_DEPTH >= 1
    assert core_constants.MAX_DEPENDENCY_GRAPH_SIZE >= 1
    assert core_constants.DEFAULT_RESOLUTION_TIMEOUT_MS >= 1
    assert core_constants.MAX_FACTORY_EXECUTION_TIME_MS >= 1
    assert core_constants.MAX_SINGLETON_CACHE_SIZE >= 1


def test_map_backend_reload_roundtrip() -> None:
    import di_effect_compat.runtime.map_backend as map_backend_module

    map_backend_module = importlib.reload(map_backend_module)
    result = map_backend_module.map_backend({'alpha': 1})
    assert result['alpha'] == 1
    assert result.to_dict() == {'alpha': 1}
    empty = map_backend_module.map_backend(None)
    assert empty.to_dict() == {}


def test_diagnostics_report_reload() -> None:
    path = importlib.util.find_spec('di_effect_core.diagnostics.core').origin
    diagnostics_core = _load_module(
        path,
        'di_effect_core.diagnostics.__coverage__',
    )
    payload = {'code': 'C1', 'message': 'msg', 'extra': 1}
    report = diagnostics_core.DiagnosticsReport.from_payload(payload)
    assert report['extra'] == 1
    assert report.to_dict()['code'] == 'C1'
    assert len(report) >= 1
    assert list(iter(report))

    assert diagnostics_core.DiagnosticsReport.from_payload(report) is report

    raw_report = diagnostics_core.DiagnosticsReport.from_payload('raw')
    assert raw_report.payload == {'value': 'raw'}

    manual = diagnostics_core.DiagnosticsReport(code='C2', message='m2', payload={'x': 1})
    data = manual.to_dict()
    assert data['code'] == 'C2'
    assert data['message'] == 'm2'
    assert manual['code'] == 'C2'
    assert manual['message'] == 'm2'
    assert set(iter(manual)) == {'x', 'code', 'message'}
    assert len(manual) == 3


def test_core_exceptions_reload() -> None:
    base_path = importlib.util.find_spec('di_effect_core.exceptions.foundation.base').origin
    config_path = importlib.util.find_spec('di_effect_core.exceptions.configuration.config').origin
    optional_path = importlib.util.find_spec('di_effect_core.exceptions.resolution.optional').origin

    base_exc = _load_module(base_path, 'di_effect_core.exceptions.foundation.base.__coverage__')
    config_exc = _load_module(
        config_path, 'di_effect_core.exceptions.configuration.config.__coverage__'
    )
    optional_exc = _load_module(
        optional_path, 'di_effect_core.exceptions.resolution.optional.__coverage__'
    )

    err = base_exc.Error('boom', code='E1', answer=42, diagnostics={'extra': 9})
    assert err.context['answer'] == 42
    assert err.with_context(extra='value').context['extra'] == 'value'
    assert err.with_code('E2').code == 'E2'
    assert err.fingerprint == 'Error:E1'
    log_dict = err.to_log_dict()
    assert log_dict['context']['diagnostics']['extra'] == 9

    config_error = config_exc.ConfigError('missing config')
    assert isinstance(config_error, Exception)
    dependency_error = optional_exc.DependencyError('missing optional')
    assert dependency_error.default_code == 'DI-OPT-001'


def test_serde_core_reload() -> None:
    path = importlib.util.find_spec('di_effect_core.serde.core').origin
    serde_core = _load_module(path, 'di_effect_core.serde.core.__coverage__')
    payload = serde_core.safe_encode({'alpha': 1})
    assert payload == {'alpha': 1}
    assert serde_core.safe_encode(['ok']) == ['ok']


def test_serde_exceptions_reload() -> None:
    path = importlib.util.find_spec('di_effect_core.serde.exceptions').origin
    serde_exceptions = _load_module(
        path,
        'di_effect_core.serde.exceptions.__coverage__',
    )
    payload = serde_exceptions.serialize_exception(ValueError('boom'))
    assert payload['type'] == 'ValueError'
    assert payload['message'] == 'boom'


def test_result_safe_reload() -> None:
    path = importlib.util.find_spec('di_effect_core.result.safe').origin
    safe_mod = _load_module(path, 'di_effect_core.result.safe.__coverage__')
    ok = safe_mod.attempt(lambda value: value + 1, 1)
    assert ok.is_success()


def test_result_outcomes_reload_fresh_module() -> None:
    from di_effect_core.result.base import Result

    path = importlib.util.find_spec('di_effect_core.result.outcomes').origin
    original_sealed = Result._sealed
    Result._sealed = False
    try:
        outcomes = _load_module(path, 'di_effect_core.result.outcomes.__coverage__')
    finally:
        Result._sealed = original_sealed

    success = outcomes.Success(7)
    failure = outcomes.Failure(ValueError('boom'))
    assert success.value == 7
    assert isinstance(failure.error, ValueError)
