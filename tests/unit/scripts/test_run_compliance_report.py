"""Tests for scripts.run.run_compliance_report."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_compliance_report


# ============================================================================
# Tests
# ============================================================================


def test_build_report_uses_format_template_schema_report_from_check_module(
    tmp_path, monkeypatch
):
    expected_schema_report = {'templates': [{'path': 'sample.toml', 'status': 'ok'}]}

    monkeypatch.setattr(run_compliance_report, 'utc_now', lambda: '2026-04-08T00:00:00Z')
    monkeypatch.setattr(
        run_compliance_report,
        '_collect_format_selection',
        lambda root: {'json_total': 1},
    )
    monkeypatch.setattr(
        run_compliance_report,
        '_collect_script_literals',
        lambda root: {'scan_total': 2},
    )
    monkeypatch.setattr(
        run_compliance_report,
        '_collect_resource_registry',
        lambda root: {'resource_count': 3},
    )
    monkeypatch.setattr(
        run_compliance_report,
        '_collect_ir_status',
        lambda root: {'runtime_exists': True},
    )

    calls = []

    def _fake_schema_report(root):
        calls.append(root)
        return expected_schema_report

    monkeypatch.setattr(
        run_compliance_report.check_format_template_schema,
        '_build_report',
        _fake_schema_report,
    )

    report = run_compliance_report._build_report(tmp_path)  # noqa: SLF001

    assert calls == [tmp_path]
    assert report == {
        'generated_at': '2026-04-08T00:00:00Z',
        'format_selection': {'json_total': 1},
        'format_template_schema': expected_schema_report,
        'script_literals': {'scan_total': 2},
        'resource_registry': {'resource_count': 3},
        'ir_runtime': {'runtime_exists': True},
    }
