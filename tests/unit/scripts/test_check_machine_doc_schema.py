"""Test machine doc schema checker.

Responsibility: Verify check_machine_doc_schema detects schema violations.
Usage: Run under pytest as part of DocOS unit validation.
Boundary: Uses temporary files only; no network, subprocess, or repo writes.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path

from scripts.checks.check_machine_doc_schema import _check_machine_doc_schemas

# ============================================================================
# Helpers
# ============================================================================


def _setup(tmp_path: Path) -> Path:
    """Create minimal registry + schema + machine doc fixtures."""
    root = tmp_path
    schema_dir = root / 'resources' / 'schema' / 'docos'
    schema_dir.mkdir(parents=True)

    # Skill interface schema
    (schema_dir / 'skill-interface.schema.json').write_text(
        json.dumps(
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
            }
        ),
        encoding='utf-8',
    )

    # Policy TOML schema
    (schema_dir / 'policy-toml.schema.json').write_text(
        json.dumps(
            {
                'type': 'object',
                'required': ['meta'],
                'properties': {
                    'meta': {
                        'type': 'object',
                        'required': ['version', 'owner'],
                    },
                },
            }
        ),
        encoding='utf-8',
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
    reg.write_text(
        '[[documents]]\npath = "skills/test/agents/interface.yaml"\n'
        'type = "machine-config"\ndomain = "skills"\n',
        encoding='utf-8',
    )
    violations = _check_machine_doc_schemas(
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
    reg.write_text(
        '[[documents]]\npath = "skills/bad/agents/interface.yaml"\n'
        'type = "machine-config"\ndomain = "skills"\n',
        encoding='utf-8',
    )
    violations = _check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert len(violations) == 1
    assert 'interface' in violations[0]


def test_valid_policy_toml_passes(tmp_path: Path):
    root = _setup(tmp_path)
    policy_dir = root / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    (policy_dir / 'test_policy.toml').write_text(
        '[meta]\nversion = 1\nowner = "team"\n',
        encoding='utf-8',
    )
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.parent.mkdir(parents=True, exist_ok=True)
    reg.write_text(
        '[[documents]]\npath = ".config/tooling/repo/test_policy.toml"\n'
        'type = "machine-policy"\ndomain = "config"\n',
        encoding='utf-8',
    )
    violations = _check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert violations == []


def test_invalid_policy_toml_detected(tmp_path: Path):
    root = _setup(tmp_path)
    policy_dir = root / '.config' / 'tooling' / 'repo'
    policy_dir.mkdir(parents=True, exist_ok=True)
    (policy_dir / 'bad.toml').write_text(
        '[defaults]\nroot = "docs"\n',
        encoding='utf-8',
    )
    reg = root / 'docs' / '_meta' / 'registry.toml'
    reg.parent.mkdir(parents=True, exist_ok=True)
    reg.write_text(
        '[[documents]]\npath = ".config/tooling/repo/bad.toml"\n'
        'type = "machine-policy"\ndomain = "config"\n',
        encoding='utf-8',
    )
    violations = _check_machine_doc_schemas(
        root,
        registry_path=Path('docs/_meta/registry.toml'),
    )
    assert len(violations) == 1
    assert 'meta' in violations[0]
