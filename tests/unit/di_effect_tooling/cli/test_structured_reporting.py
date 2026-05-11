"""Tests for structured CLI report emission."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from io import StringIO

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.cli.reporting.structured as structured_module
from tests._json import parse_json_mapping_text

# ============================================================================
# Private Helpers
# ============================================================================


def _reload_structured() -> object:
    importlib.reload(output_module)
    return importlib.reload(structured_module)


# ============================================================================
# Tests
# ============================================================================


def test_emit_structured_report_renders_and_preserves_payload(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    module = _reload_structured()
    monkeypatch.setenv(output_module.LOG_JSON_ENV, '1')
    buffer = StringIO()
    sections = [{'title': 'Summary', 'rows': [{'label': 'Status', 'value': 'ok'}]}]
    module.emit_structured_report(
        'Demo Report',
        sections,
        stream=buffer,
        report_type='demo_report',
    )
    payload = parse_json_mapping_text(buffer.getvalue())
    assert payload['message'] == 'Demo Report\n===========\n\nSummary\n  Status : ok'
    assert payload['report_type'] == 'demo_report'
    assert payload['report_title'] == 'Demo Report'
    assert payload['report_sections'] == sections
