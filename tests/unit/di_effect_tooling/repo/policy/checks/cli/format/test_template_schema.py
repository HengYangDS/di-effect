"""Tests for the format-template schema CLI."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
import di_effect_tooling.repo.policy.checks.cli.format.template_schema as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.repo.policy.checks.cli.reporting import capture_lines

# ============================================================================
# Tests
# ============================================================================


def test_main_binds_check_and_output(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    captured = {}

    def _fake_write(report: object, output: Path, check: bool) -> str:
        captured['output'] = output
        captured['check'] = check
        return 'current'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'build_format_template_schema_report', lambda root: {})
    monkeypatch.setattr(module, 'write_format_template_schema_report', _fake_write)
    monkeypatch.setattr(module, 'collect_format_template_schema_issues', lambda report: [])
    monkeypatch.setattr(
        module,
        'render_format_template_schema_output_issue',
        lambda status, output_label: None,
    )
    monkeypatch.setattr(
        module,
        'render_format_template_schema_summary_rows',
        lambda report, output_label, output_status: [],
    )
    monkeypatch.setattr(
        module,
        'render_format_template_schema_success_detail',
        lambda output_status, output_label: 'ok',
    )

    output = tmp_path / 'report.json'
    exit_code = module.main(['--check', '--output', str(output)])

    assert exit_code == 0
    assert captured == {
        'output': output,
        'check': True,
    }


def test_run_emits_failure_report_when_template_report_has_validation_issues(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reports = []
    output = tmp_path / 'var' / 'reports' / 'format-template-schema.json'
    output_label = 'var/reports/format-template-schema.json'
    report = {
        'generated_at': '2026-03-30T00:00:00Z',
        'schema_path': 'resources/schema/format-config.schema.json',
        'schema_errors': [],
        'templates': [
            {
                'path': 'templates/config.example.toml',
                'status': 'invalid',
                'errors': ['templates/config.example.toml: missing required key "name"'],
            }
        ],
        'total_templates': 1,
        'invalid_templates': 1,
        'missing_templates': 0,
        'error_count': 1,
    }
    report_sections = [
        {
            'title': 'Summary',
            'rows': [
                {'label': 'Status', 'value': 'failed'},
                {'label': 'Schema', 'value': 'resources/schema/format-config.schema.json'},
                {'label': 'Templates', 'value': 1},
                {'label': 'Invalid templates', 'value': 1},
                {'label': 'Missing templates', 'value': 0},
                {'label': 'Report', 'value': output_label},
                {'label': 'Report status', 'value': 'written'},
                {'label': 'Issues', 'value': 1},
            ],
        },
        {
            'title': 'Issues',
            'bullets': ['templates/config.example.toml: missing required key "name"'],
        },
        {
            'title': 'Hint',
            'bullets': ['fix template/schema violations and regenerate the report'],
        },
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'build_format_template_schema_report', lambda root: report)
    monkeypatch.setattr(
        module,
        'write_format_template_schema_report',
        lambda report, output, check: 'written',
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run_format_template_schema_check(TestNamespace(output=output, check=False))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                module.CHECK_TITLE,
                rows=[
                    ('Schema', 'resources/schema/format-config.schema.json'),
                    ('Templates', 1),
                    ('Invalid templates', 1),
                    ('Missing templates', 0),
                    ('Report', output_label),
                    ('Report status', 'written'),
                ],
                issues=['templates/config.example.toml: missing required key "name"'],
                hint='fix template/schema violations and regenerate the report',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': module.CHECK_TITLE,
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_failure_report_when_report_file_is_out_of_date(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reports = []
    output = tmp_path / 'var' / 'reports' / 'format-template-schema.json'
    output_label = 'var/reports/format-template-schema.json'
    report = {
        'generated_at': '2026-03-30T00:00:00Z',
        'schema_path': 'resources/schema/format-config.schema.json',
        'schema_errors': [],
        'templates': [],
        'total_templates': 0,
        'invalid_templates': 0,
        'missing_templates': 0,
        'error_count': 0,
    }
    report_sections = [
        {
            'title': 'Summary',
            'rows': [
                {'label': 'Status', 'value': 'failed'},
                {'label': 'Schema', 'value': 'resources/schema/format-config.schema.json'},
                {'label': 'Templates', 'value': 0},
                {'label': 'Invalid templates', 'value': 0},
                {'label': 'Missing templates', 'value': 0},
                {'label': 'Report', 'value': output_label},
                {'label': 'Report status', 'value': 'out of date'},
                {'label': 'Issues', 'value': 1},
            ],
        },
        {
            'title': 'Issues',
            'bullets': ['Report out of date: var/reports/format-template-schema.json'],
        },
        {
            'title': 'Hint',
            'bullets': ['fix template/schema violations and regenerate the report'],
        },
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'build_format_template_schema_report', lambda root: report)
    monkeypatch.setattr(
        module,
        'write_format_template_schema_report',
        lambda report, output, check: 'out_of_date',
    )
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run_format_template_schema_check(TestNamespace(output=output, check=True))  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                module.CHECK_TITLE,
                rows=[
                    ('Schema', 'resources/schema/format-config.schema.json'),
                    ('Templates', 0),
                    ('Invalid templates', 0),
                    ('Missing templates', 0),
                    ('Report', output_label),
                    ('Report status', 'out of date'),
                ],
                issues=[f'Report out of date: {output_label}'],
                hint='fix template/schema violations and regenerate the report',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': module.CHECK_TITLE,
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_template_report_is_current(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    messages = capture_lines(monkeypatch)
    output = tmp_path / 'var' / 'reports' / 'format-template-schema.json'
    report = {
        'generated_at': '2026-03-30T00:00:00Z',
        'schema_path': 'resources/schema/format-config.schema.json',
        'schema_errors': [],
        'templates': [],
        'total_templates': 0,
        'invalid_templates': 0,
        'missing_templates': 0,
        'error_count': 0,
    }

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'build_format_template_schema_report', lambda root: report)
    monkeypatch.setattr(
        module,
        'write_format_template_schema_report',
        lambda report, output, check: 'current',
    )
    exit_code = module._run_format_template_schema_check(TestNamespace(output=output, check=True))  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Format template schema passed: report current at var/reports/format-template-schema.json.'
    ]
