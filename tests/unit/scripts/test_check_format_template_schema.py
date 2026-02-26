"""Tests for format template schema checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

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
