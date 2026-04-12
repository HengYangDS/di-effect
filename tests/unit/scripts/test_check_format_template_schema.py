"""Tests for format template schema checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_format_template_schema as schema_check

# ============================================================================
# Helpers
# ============================================================================


def _configure_paths(monkeypatch):
    monkeypatch.setattr(
        schema_check,
        'SCHEMA_PATH',
        Path('resources/schema/format-config.schema.json'),
    )
    monkeypatch.setattr(schema_check, 'DEFAULT_TEMPLATES', ['templates/config.example.toml'])
    monkeypatch.setattr(schema_check, 'TEMPLATE_GLOB', 'var/templates/format/*.toml')


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_build_report_missing_schema(tmp_path, monkeypatch):
    _configure_paths(monkeypatch)
    template_path = tmp_path / 'templates' / 'config.example.toml'
    _write(template_path, 'name = "sample"\n')
    report = schema_check._build_report(tmp_path)
    assert report['schema_errors']
    assert report['templates'][0]['status'] == 'invalid'
    assert report['error_count'] >= 1


def test_run_prepares_cli_args_before_dispatch(monkeypatch, tmp_path: Path):
    calls = {}

    def _fake_prepare_cli_args(ctx_value, **kwargs):
        calls['ctx'] = ctx_value
        calls['prepare_kwargs'] = dict(kwargs)
        return SimpleNamespace(output=kwargs['output'], check=kwargs['check'])

    def _fake_run(args, *, root):
        calls['run_args'] = args
        calls['run_root'] = root
        return 7

    monkeypatch.setattr(schema_check, 'prepare_cli_args', _fake_prepare_cli_args)
    monkeypatch.setattr(schema_check, '_run', _fake_run)
    monkeypatch.setattr(schema_check, 'repo_root', lambda: tmp_path)

    output = tmp_path / 'report.json'
    code = schema_check.run(
        ctx=None,
        output=output,
        check=True,
        config_path='config.toml',
        config_section='tools.checks',
        log_json=True,
    )

    assert code == 7
    assert calls['prepare_kwargs']['config_path'] == 'config.toml'
    assert calls['prepare_kwargs']['config_section'] == 'tools.checks'
    assert calls['prepare_kwargs']['log_json'] is True
    assert calls['prepare_kwargs']['script_path'] == Path(schema_check.__file__)
    assert calls['run_args'].output == output
    assert calls['run_args'].check is True
    assert calls['run_root'] == tmp_path


def test_build_report_invalid_toml(tmp_path, monkeypatch):
    _configure_paths(monkeypatch)
    schema_path = tmp_path / 'resources' / 'schema' / 'format-config.schema.json'
    _write(schema_path, '{"type": "object", "properties": {"name": {"type": "string"}}}')
    template_path = tmp_path / 'templates' / 'config.example.toml'
    _write(template_path, 'name = \n')
    report = schema_check._build_report(tmp_path)
    errors = report['templates'][0]['errors']
    assert report['templates'][0]['status'] == 'invalid'
    assert any('Template TOML invalid' in err for err in errors)


def test_build_report_missing_required_keys(tmp_path, monkeypatch):
    _configure_paths(monkeypatch)
    schema_path = tmp_path / 'resources' / 'schema' / 'format-config.schema.json'
    _write(
        schema_path,
        '{"type": "object", "required": ["name"], "properties": {"name": {"type": "string"}}}',
    )
    template_path = tmp_path / 'templates' / 'config.example.toml'
    _write(template_path, 'title = "sample"\n')
    report = schema_check._build_report(tmp_path)
    errors = report['templates'][0]['errors']
    assert report['templates'][0]['status'] == 'invalid'
    assert any('missing required key' in err for err in errors)


def test_run_emits_failure_report_when_template_report_has_validation_issues(tmp_path, monkeypatch):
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

    monkeypatch.setattr(schema_check, '_build_report', lambda root: report)
    monkeypatch.setattr(schema_check, '_write_report', lambda report, output, check: 'written')
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = schema_check._run(SimpleNamespace(output=output, check=False), root=tmp_path)  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Format template schema',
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
                'report_title': 'Format template schema',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_failure_report_when_report_file_is_out_of_date(tmp_path, monkeypatch):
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

    monkeypatch.setattr(schema_check, '_build_report', lambda root: report)
    monkeypatch.setattr(schema_check, '_write_report', lambda report, output, check: 'out_of_date')
    monkeypatch.setattr(
        reporting_module, 'emit_report', lambda report, **kwargs: reports.append((report, kwargs))
    )

    exit_code = schema_check._run(SimpleNamespace(output=output, check=True), root=tmp_path)  # noqa: SLF001

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Format template schema',
                rows=[
                    ('Schema', 'resources/schema/format-config.schema.json'),
                    ('Templates', 0),
                    ('Invalid templates', 0),
                    ('Missing templates', 0),
                    ('Report', output_label),
                    ('Report status', 'out of date'),
                ],
                issues=['Report out of date: {0}'.format(output_label)],
                hint='fix template/schema violations and regenerate the report',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Format template schema',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_template_report_is_current(tmp_path, monkeypatch):
    messages = []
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

    monkeypatch.setattr(schema_check, '_build_report', lambda root: report)
    monkeypatch.setattr(schema_check, '_write_report', lambda report, output, check: 'current')
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = schema_check._run(SimpleNamespace(output=output, check=True), root=tmp_path)  # noqa: SLF001

    assert exit_code == 0
    assert messages == [
        'Format template schema passed: report current at var/reports/format-template-schema.json.'
    ]
