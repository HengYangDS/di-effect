"""Tests for skill reference external-source trust-boundary scanning."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_demo_skill_with_reference(tmp_path: Path, reference_text: str) -> None:
    skill_root = tmp_path / 'skills' / 'demo'
    reference_path = skill_root / 'references' / 'external.md'
    (skill_root / 'agents').mkdir(parents=True)
    reference_path.parent.mkdir()
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            'name: demo\n'
            'description: Demo skill. Use when validating skill discovery.\n'
            '---\n\n'
            '# Demo\n\n'
            '## References\n\n'
            '- External source workflow: [references/external.md](references/external.md)\n'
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
    write_toml_text_file(
        skill_root / 'agents' / 'interface.yaml.meta.toml',
        (
            '# Sidecar metadata for interface.yaml\n'
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
    )
    reference_path.write_text(reference_text, encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_skill_scan_requires_trust_boundary_for_external_skills_in_references(
    tmp_path: Path,
) -> None:
    _write_demo_skill_with_reference(
        tmp_path,
        'Install an external skill from a GitHub repo path when the workflow needs it.\n',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['external_skill_without_trust_boundary']
    assert rows[0]['path'] == 'skills/demo/references/external.md'
    assert rows[0]['evidence'] == (
        "skills/demo/references/external.md mentions 'external skill' "
        'without provenance or trust boundary'
    )


def test_skill_scan_accepts_reference_external_skill_trust_boundary(tmp_path: Path) -> None:
    _write_demo_skill_with_reference(
        tmp_path,
        (
            'Install an external skill from a GitHub repo path only after provenance, '
            'pinned revision, trusted source review, and approval are recorded.\n'
        ),
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['opportunity_count'] == 0
    assert payload['opportunities'] == []
