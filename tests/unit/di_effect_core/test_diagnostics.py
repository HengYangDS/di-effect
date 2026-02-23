"""Tests for diagnostics data objects."""

# ============================================================================
# Imports
# ============================================================================

import importlib

import di_effect_core.diagnostics.core as diagnostics_core

# ============================================================================
# Helpers
# ============================================================================


def _reload_diagnostics():
    return importlib.reload(diagnostics_core)


# ============================================================================
# Tests
# ============================================================================


def test_diagnostics_report_from_payload_mapping():
    module = _reload_diagnostics()
    payload = {'code': 'DI-TEST-001', 'message': 'boom', 'detail': 1}
    report = module.DiagnosticsReport.from_payload(payload)
    assert report.code == 'DI-TEST-001'
    assert report.message == 'boom'
    assert report['detail'] == 1
    assert report['code'] == 'DI-TEST-001'
    assert report['message'] == 'boom'
    assert report.to_dict() == payload


def test_diagnostics_report_from_payload_value():
    module = _reload_diagnostics()
    report = module.DiagnosticsReport.from_payload(123, code='DI-TEST-002', message='value')
    assert report.payload == {'value': 123}
    data = report.to_dict()
    assert data['value'] == 123
    assert data['code'] == 'DI-TEST-002'
    assert data['message'] == 'value'


def test_diagnostics_report_mapping_interface():
    module = _reload_diagnostics()
    report = module.DiagnosticsReport(code='DI-TEST-003', message='ok', payload={'a': 1})
    assert len(report) == 3
    assert set(iter(report)) == {'a', 'code', 'message'}
    assert report['a'] == 1
    assert report['code'] == 'DI-TEST-003'
    assert report['message'] == 'ok'
    try:
        _ = report['missing']
    except KeyError as exc:
        assert exc.args[0] == 'missing'
    else:
        raise AssertionError('Expected KeyError')


def test_diagnostics_report_from_payload_report():
    module = _reload_diagnostics()
    report = module.DiagnosticsReport(code='DI-TEST-004', message='ok', payload={'x': 1})
    assert module.DiagnosticsReport.from_payload(report) is report


def test_diagnostics_report_from_payload_defaults_and_identity():
    module = _reload_diagnostics()
    report = module.DiagnosticsReport.from_payload({'message': 'hello'}, code='DI-TEST-006')
    assert report.message == 'hello'
    assert module.DiagnosticsReport.from_payload(report) is report


def test_diagnostics_report_iter_and_len_with_payload_keys():
    module = _reload_diagnostics()
    payload = {'code': 'override', 'message': 'override', 'x': 1}
    report = module.DiagnosticsReport(code='DI-TEST-005', message='ok', payload=payload)
    assert set(iter(report)) == {'code', 'message', 'x'}
    assert len(report) == 3


def test_diagnostics_report_payload_value_branch():
    module = _reload_diagnostics()
    report = module.DiagnosticsReport.from_payload('raw')
    assert report.payload == {'value': 'raw'}
    assert report.code is None
    assert report.message is None


def test_diagnostics_report_code_message_outside_payload():
    module = _reload_diagnostics()
    report = module.DiagnosticsReport(code='DI-TEST-006', message='ok', payload={})
    data = report.to_dict()
    assert data == {'code': 'DI-TEST-006', 'message': 'ok'}
    assert report['code'] == 'DI-TEST-006'
    assert report['message'] == 'ok'
    assert set(iter(report)) == {'code', 'message'}
    assert len(report) == 2
