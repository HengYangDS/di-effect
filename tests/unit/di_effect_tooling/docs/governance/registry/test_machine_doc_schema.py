"""Tests for machine-doc schema governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.registry.machine_doc_schema as module
from di_effect_stdlib.config.loaders.formats.toml import write_toml_mapping
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace
from tests._toml import write_toml_mapping_text_file
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_check_error
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_check_success
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_failure_report
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_lines
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_reports

# ============================================================================
# Private Helpers
# ============================================================================


def _setup_machine_schema_fixtures(tmp_path: Path) -> Path:
    root = tmp_path
    schema_dir = root / 'resources' / 'schema' / 'docos'
    schema_dir.mkdir(parents=True)

    write_json_mapping_file(
        schema_dir / 'skill-interface.schema.json',
        {
            'type': 'object',
            'required': ['interface'],
            'properties': {
                'interface': {
                    'type': 'object',
                    'required': ['display_name'],
                    'properties': {
                        'display_name': {'type': 'string', 'minLength': 1},
                    },
                },
            },
        },
        indent=None,
    )
    write_json_mapping_file(
        schema_dir / 'policy-toml.schema.json',
        {
            'type': 'object',
            'required': ['meta'],
            'properties': {
                'meta': {
                    'type': 'object',
                    'required': ['version', 'owner'],
                },
            },
        },
        indent=None,
    )
    return root


# ============================================================================
# Tests
# ============================================================================


def test_valid_skill_yaml_passes(tmp_path: Path) -> None:
    root = _setup_machine_schema_fixtures(tmp_path)
    skill_dir = root / 'skills' / 'test' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text(
        'interface:\n  display_name: "Test Skill"\n',
        encoding='utf-8',
    )
    registry_path = root / 'docs' / '_meta' / 'registry.toml'
    registry_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        registry_path,
        '[[documents]]\npath = "skills/test/agents/interface.yaml"\n'
        'type = "machine-config"\ndomain = "skills"\n',
    )
    violations = module._check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert violations == []


def test_invalid_skill_yaml_detected(tmp_path: Path) -> None:
    root = _setup_machine_schema_fixtures(tmp_path)
    skill_dir = root / 'skills' / 'bad' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text('other_key: true\n', encoding='utf-8')
    registry_path = root / 'docs' / '_meta' / 'registry.toml'
    registry_path.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        registry_path,
        '[[documents]]\npath = "skills/bad/agents/interface.yaml"\n'
        'type = "machine-config"\ndomain = "skills"\n',
    )
    violations = module._check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert len(violations) == 1
    assert 'interface' in violations[0]


def test_valid_policy_toml_passes(tmp_path: Path) -> None:
    root = _setup_machine_schema_fixtures(tmp_path)
    policy_dir = root / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(policy_dir / 'test_policy.toml', {'meta': {'version': 1, 'owner': 'team'}})
    registry_path = root / 'docs' / '_meta' / 'registry.toml'
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        registry_path,
        {
            'documents': [
                {
                    'path': '.config/tooling/repo/test_policy.toml',
                    'type': 'machine-policy',
                    'domain': 'config',
                }
            ]
        },
    )
    violations = module._check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert violations == []


def test_invalid_policy_toml_detected(tmp_path: Path) -> None:
    root = _setup_machine_schema_fixtures(tmp_path)
    policy_dir = root / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(policy_dir / 'bad.toml', {'defaults': {'root': 'docs'}})
    registry_path = root / 'docs' / '_meta' / 'registry.toml'
    registry_path.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        registry_path,
        {
            'documents': [
                {
                    'path': '.config/tooling/repo/bad.toml',
                    'type': 'machine-policy',
                    'domain': 'config',
                }
            ]
        },
    )
    violations = module._check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert len(violations) == 1
    assert 'meta' in violations[0]


def test_run_emits_failure_report_when_machine_doc_violations_exist(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reports = capture_reports(monkeypatch)
    violations = ['skills/test/agents/interface.yaml: "interface" is a required property']
    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, '_check_machine_doc_schemas', lambda **kwargs: violations)

    exit_code = module.run(
        TestNamespace(
            registry='docs/_meta/registry.toml',
            schema_dir='resources/schema/docos',
        )
    )

    assert exit_code == 1
    assert_failure_report(
        reports,
        'Machine doc schema',
        issues=violations,
        hint='fix machine document payloads or align them with the referenced JSON Schemas',
    )


def test_run_emits_success_when_machine_doc_schemas_are_valid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, '_check_machine_doc_schemas', lambda **kwargs: [])

    exit_code = module.run(
        TestNamespace(
            registry='docs/_meta/registry.toml',
            schema_dir='resources/schema/docos',
        )
    )

    assert exit_code == 0
    assert_check_success(messages, 'Machine doc schema')


def test_run_emits_error_when_machine_doc_schema_runtime_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(
        module,
        '_check_machine_doc_schemas',
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError('schema load failed')),
    )

    exit_code = module.run(
        TestNamespace(
            registry='docs/_meta/registry.toml',
            schema_dir='resources/schema/docos',
        )
    )

    assert exit_code == 2
    assert_check_error(messages, 'Machine doc schema', 'schema load failed')
