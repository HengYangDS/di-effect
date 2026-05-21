"""Tests for skill opportunity interface metadata checks."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_demo_skill_with_interface(tmp_path: Path) -> None:
    skill_root = tmp_path / 'skills' / 'demo'
    (skill_root / 'agents').mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            'name: demo\n'
            'description: Demo skill. Use when validating skill discovery.\n'
            '---\n\n'
            '# Demo\n\n'
            '## References\n\n'
            'No bundled references.\n'
        ),
        encoding='utf-8',
    )
    (skill_root / 'agents' / 'interface.yaml').write_text(
        (
            'interface:\n'
            '  display_name: "Demo"\n'
            '  short_description: "Demo"\n'
            '  default_prompt: "Use $demo to validate skill discovery."\n'
        ),
        encoding='utf-8',
    )


def _write_interface_meta(
    tmp_path: Path,
    *,
    schema_ref: str = 'resources/schema/docos/skill-interface.schema.json',
) -> None:
    write_toml_text_file(
        tmp_path / 'skills' / 'demo' / 'agents' / 'interface.yaml.meta.toml',
        (
            '# Sidecar metadata for interface.yaml\n'
            'owner = "architecture-committee"\n'
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            f'schema_ref = "{schema_ref}"\n'
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_skill_opportunity_report_requires_interface_meta_sidecar(
    tmp_path: Path,
) -> None:
    _write_demo_skill_with_interface(tmp_path)

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['missing_interface_meta']
    assert rows[0]['evidence'] == 'skills/demo/agents/interface.yaml.meta.toml'


def test_build_skill_opportunity_report_validates_interface_meta_schema_ref(
    tmp_path: Path,
) -> None:
    _write_demo_skill_with_interface(tmp_path)
    _write_interface_meta(tmp_path, schema_ref='resources/schema/other.schema.json')

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['interface_meta_schema_mismatch']
    assert rows[0]['evidence'] == (
        'skills/demo/agents/interface.yaml.meta.toml schema_ref must be '
        "'resources/schema/docos/skill-interface.schema.json'"
    )
