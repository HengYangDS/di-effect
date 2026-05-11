"""Tests for format-template schema report helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.format.template_schema as module
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _configure_paths(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        module,
        'SCHEMA_REL_PATH',
        Path('resources/schema/format-config.schema.json'),
    )
    monkeypatch.setattr(module, 'DEFAULT_TEMPLATES', ('templates/config.example.toml',))
    monkeypatch.setattr(module, 'TEMPLATE_GLOB', 'var/templates/format/*.toml')


# ============================================================================
# Tests
# ============================================================================


def test_build_report_missing_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_paths(monkeypatch)
    template_path = tmp_path / 'templates' / 'config.example.toml'
    write_text_fixture(template_path, 'name = "sample"\n')

    report = module.build_format_template_schema_report(tmp_path)

    assert report['schema_errors']
    assert report['templates'][0]['status'] == 'invalid'
    assert report['error_count'] >= 1


def test_build_report_invalid_toml(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _configure_paths(monkeypatch)
    schema_path = tmp_path / 'resources' / 'schema' / 'format-config.schema.json'
    write_text_fixture(
        schema_path, '{"type": "object", "properties": {"name": {"type": "string"}}}'
    )
    template_path = tmp_path / 'templates' / 'config.example.toml'
    write_text_fixture(template_path, 'name = \n')

    report = module.build_format_template_schema_report(tmp_path)

    errors = report['templates'][0]['errors']
    assert report['templates'][0]['status'] == 'invalid'
    assert any('Template TOML invalid' in err for err in errors)


def test_build_report_missing_required_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _configure_paths(monkeypatch)
    schema_path = tmp_path / 'resources' / 'schema' / 'format-config.schema.json'
    write_text_fixture(
        schema_path,
        '{"type": "object", "required": ["name"], "properties": {"name": {"type": "string"}}}',
    )
    template_path = tmp_path / 'templates' / 'config.example.toml'
    write_text_fixture(template_path, 'title = "sample"\n')

    report = module.build_format_template_schema_report(tmp_path)

    errors = report['templates'][0]['errors']
    assert report['templates'][0]['status'] == 'invalid'
    assert any('missing required key' in err for err in errors)
