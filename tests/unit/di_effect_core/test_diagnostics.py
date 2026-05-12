"""Tests for diagnostics data objects."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_core.diagnostics.core as diagnostics_core

# ============================================================================
# Tests
# ============================================================================


def test_diagnostics_report_from_payload_mapping() -> None:
    module = diagnostics_core
    payload = {'code': 'DI-TEST-001', 'message': 'boom', 'detail': 1}
    report = module.DiagnosticsReport.from_payload(payload)
    assert report.code == 'DI-TEST-001'
    assert report.message == 'boom'
    assert report['detail'] == 1
    assert report['code'] == 'DI-TEST-001'
    assert report['message'] == 'boom'
    assert report.to_dict() == payload


def test_diagnostics_report_from_payload_value() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport.from_payload(123, code='DI-TEST-002', message='value')
    assert report.payload == {'value': 123}
    data = report.to_dict()
    assert data['value'] == 123
    assert data['code'] == 'DI-TEST-002'
    assert data['message'] == 'value'


def test_diagnostics_report_mapping_interface() -> None:
    module = diagnostics_core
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


def test_diagnostics_report_from_payload_report() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport(code='DI-TEST-004', message='ok', payload={'x': 1})
    assert module.DiagnosticsReport.from_payload(report) is report


def test_diagnostics_report_from_payload_defaults_and_identity() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport.from_payload({'message': 'hello'}, code='DI-TEST-006')
    assert report.message == 'hello'
    assert module.DiagnosticsReport.from_payload(report) is report


def test_diagnostics_report_iter_and_len_with_payload_keys() -> None:
    module = diagnostics_core
    payload = {'code': 'override', 'message': 'override', 'x': 1}
    report = module.DiagnosticsReport(code='DI-TEST-005', message='ok', payload=payload)
    assert set(iter(report)) == {'code', 'message', 'x'}
    assert len(report) == 3


def test_diagnostics_report_payload_value_branch() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport.from_payload('raw')
    assert report.payload == {'value': 'raw'}
    assert report.code is None
    assert report.message is None


def test_diagnostics_report_code_message_outside_payload() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport(code='DI-TEST-006', message='ok', payload={})
    data = report.to_dict()
    assert data == {'code': 'DI-TEST-006', 'message': 'ok'}
    assert report['code'] == 'DI-TEST-006'
    assert report['message'] == 'ok'
    assert set(iter(report)) == {'code', 'message'}
    assert len(report) == 2


def test_diagnostics_report_skips_payload_code_message() -> None:
    module = diagnostics_core
    payload = {'code': 'payload', 'message': 'payload', 'x': 1}
    report = module.DiagnosticsReport(code='override', message='override', payload=payload)
    assert report.code == 'override'
    assert report.message == 'override'
    assert report.to_dict() == payload
    assert set(iter(report)) == {'code', 'message', 'x'}
    assert len(report) == 3


def test_diagnostics_report_missing_code_message_lookup() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport(payload={'x': 1})
    with pytest.raises(KeyError):
        _ = report['code']
    with pytest.raises(KeyError):
        _ = report['message']


def test_diagnostics_report_code_message_accessors_and_len() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport(code='DI-TEST-007', message='ok', payload={'x': 2})
    assert report['code'] == 'DI-TEST-007'
    assert report['message'] == 'ok'
    assert report.to_dict() == {'x': 2, 'code': 'DI-TEST-007', 'message': 'ok'}
    assert set(iter(report)) == {'x', 'code', 'message'}
    assert len(report) == 3


def test_diagnostics_report_from_payload_identity_branch() -> None:
    module = diagnostics_core
    report = module.DiagnosticsReport(code='DI-TEST-008', message='ok', payload={'x': 1})
    assert module.DiagnosticsReport.from_payload(report) is report
