"""Test machine doc schema checker.

Responsibility: Verify check_machine_doc_schema detects schema violations.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
from di_effect_stdlib.config.loaders.files import write_toml_mapping
from scripts.checks import check_machine_doc_schema as module
from tests._json import write_json_mapping_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Helpers
# ============================================================================


def _setup(tmp_path: Path) -> Path:
    """Create minimal registry + schema + machine doc fixtures."""
    root = tmp_path
    schema_dir = root / 'resources' / 'schema' / 'docos'
    schema_dir.mkdir(parents=True)

    # Skill interface schema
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

    # Policy TOML schema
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


def test_valid_skill_yaml_passes(tmp_path: Path):
    root = _setup(tmp_path)
    skill_dir = root / 'skills' / 'test' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text(
        'interface:\n  display_name: "Test Skill"\n',
        encoding='utf-8',
    )
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        reg,
        '[[documents]]\npath = "skills/test/agents/interface.yaml"\n'
        'type = "machine-config"\ndomain = "skills"\n',
    )
    violations = module._check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert violations == []


def test_invalid_skill_yaml_detected(tmp_path: Path):
    root = _setup(tmp_path)
    skill_dir = root / 'skills' / 'bad' / 'agents'
    skill_dir.mkdir(parents=True)
    (skill_dir / 'interface.yaml').write_text(
        'other_key: true\n',
        encoding='utf-8',
    )
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.parent.mkdir(parents=True)
    write_toml_mapping_text_file(
        reg,
        '[[documents]]\npath = "skills/bad/agents/interface.yaml"\n'
        'type = "machine-config"\ndomain = "skills"\n',
    )
    violations = module._check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert len(violations) == 1
    assert 'interface' in violations[0]


def test_valid_policy_toml_passes(tmp_path: Path):
    root = _setup(tmp_path)
    policy_dir = root / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(policy_dir / 'test_policy.toml', {'meta': {'version': 1, 'owner': 'team'}})
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        reg,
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


def test_invalid_policy_toml_detected(tmp_path: Path):
    root = _setup(tmp_path)
    policy_dir = root / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(policy_dir / 'bad.toml', {'defaults': {'root': 'docs'}})
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.parent.mkdir(parents=True, exist_ok=True)
    write_toml_mapping(
        reg,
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


def test_run_emits_failure_report_when_machine_doc_violations_exist(monkeypatch):
    reports = []
    violations = ['skills/test/agents/interface.yaml: "interface" is a required property']
    report_sections = [
        {
            'title': 'Summary',
            'rows': [
                {'label': 'Status', 'value': 'failed'},
                {'label': 'Issues', 'value': 1},
            ],
        },
        {
            'title': 'Issues',
            'bullets': violations,
        },
        {
            'title': 'Hint',
            'bullets': [
                'fix machine document payloads or align them with the referenced JSON Schemas'
            ],
        },
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, '_check_machine_doc_schemas', lambda **kwargs: violations)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            registry='docs/_meta/registry.toml',
            schema_dir='resources/schema/docos',
        )
    )

    assert exit_code == 1
    assert reports == [
        (
            rendering_module.render_check_failure_report(
                'Machine doc schema',
                issues=violations,
                hint='fix machine document payloads or align them with the referenced JSON Schemas',
            ),
            {
                'level': 'error',
                'report_type': 'check_failure',
                'report_title': 'Machine doc schema',
                'report_sections': report_sections,
            },
        )
    ]


def test_run_emits_success_when_machine_doc_schemas_are_valid(monkeypatch):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, '_check_machine_doc_schemas', lambda **kwargs: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            registry='docs/_meta/registry.toml',
            schema_dir='resources/schema/docos',
        )
    )

    assert exit_code == 0
    assert messages == ['Machine doc schema passed.']


def test_run_emits_error_when_machine_doc_schema_runtime_fails(monkeypatch):
    messages = []

    def _capture(message, **kwargs):
        messages.append(message)

    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(
        module,
        '_check_machine_doc_schemas',
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError('schema load failed')),
    )
    monkeypatch.setattr(reporting_module, 'emit_line', _capture)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(
            registry='docs/_meta/registry.toml',
            schema_dir='resources/schema/docos',
        )
    )

    assert exit_code == 2
    assert messages == ['Machine doc schema error: schema load failed.']
