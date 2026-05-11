"""Tests for docs auto-optimization control runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.automation.optimize.control as optimize_control
from di_effect_tooling.docs.automation.optimize.options import AutoOptimizationOptions
from tests._json import load_json_mapping_file

# ============================================================================
# Tests
# ============================================================================


def test_run_auto_optimization_writes_skipped_report_when_scope_empty(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr(optimize_control, 'resolve_scope', lambda **kwargs: [])

    summary = optimize_control.run_auto_optimization(
        tmp_path,
        options=AutoOptimizationOptions(
            paths=(),
            base=None,
            head=None,
            apply=True,
            checks=True,
            lint_checks=True,
            optimize_markdown=True,
            optimize_mermaid=True,
            run_workflow=True,
            workflow_skip_likec4=True,
            compare_cache=True,
            max_warnings=0,
            max_workflow_seconds=None,
            fallback_full_scope=False,
            fail_on_unfixed=False,
            report_path='var/reports/docs-optimize.json',
        ),
    )

    payload = load_json_mapping_file(tmp_path / 'var' / 'reports' / 'docs-optimize.json')

    assert summary['exit_code'] == 0
    assert summary['messages'] == ['No markdown files selected for auto optimization.']
    assert payload['summary'] == {'status': 'skipped', 'reason': 'empty_scope'}


def test_run_auto_optimization_reports_scope_and_remaining(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    readme = tmp_path / 'README.md'
    readme.write_text('# README\n', encoding='utf-8')
    calls = {}

    monkeypatch.setattr(optimize_control, 'resolve_scope', lambda **kwargs: [readme])

    def _fake_cycle(**kwargs: object) -> object:
        calls['kwargs'] = dict(kwargs)
        return {
            'detected_before': {'totals': {'markdown_compact_metric_lines': 1}},
            'detected_after': {'totals': {'markdown_compact_metric_lines': 1}},
            'actions': [{'label': 'Normalize compact markdown metrics', 'exit_code': 0}],
            'checks_run': [{'label': 'Check markdown line breaks', 'exit_code': 0}],
            'summary': {
                'remaining_opportunities': 1,
                'exit_code': 2,
                'status': 'failed',
            },
        }

    monkeypatch.setattr(optimize_control, 'execute_opportunity_cycle', _fake_cycle)

    summary = optimize_control.run_auto_optimization(
        tmp_path,
        options=AutoOptimizationOptions(
            paths=(Path('README.md'),),
            base='HEAD~1',
            head='HEAD',
            apply=True,
            checks=True,
            lint_checks=True,
            optimize_markdown=True,
            optimize_mermaid=True,
            run_workflow=True,
            workflow_skip_likec4=True,
            compare_cache=True,
            max_warnings=0,
            max_workflow_seconds=None,
            fallback_full_scope=False,
            fail_on_unfixed=True,
            report_path='var/reports/docs-optimize.json',
        ),
    )

    assert calls['kwargs']['scope'] == [readme]
    assert summary['exit_code'] == 2
    assert summary['messages'][0] == 'Docs auto optimization scope: 1 file(s).'
    assert summary['messages'][1].endswith('var/reports/docs-optimize.json')
    assert summary['messages'][2] == 'Remaining opportunities: 1'
    assert summary['payload']['options']['optimize_mermaid'] is True
    assert summary['payload']['summary']['remaining_opportunities'] == 1
