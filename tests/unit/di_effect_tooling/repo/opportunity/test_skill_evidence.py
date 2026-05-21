"""Tests for skill opportunity evidence mining."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_demo_skill(tmp_path: Path) -> None:
    skill_root = tmp_path / 'skills' / 'demo'
    (skill_root / 'agents').mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            'name: demo\n'
            'description: Demo skill. Use when validating skill evidence.\n'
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
            '  default_prompt: "Use $demo to validate skill evidence."\n'
        ),
        encoding='utf-8',
    )
    write_toml_text_file(
        skill_root / 'agents' / 'interface.yaml.meta.toml',
        (
            'owner = "architecture-committee"\n'
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
    )


def _write_skill_contract(tmp_path: Path) -> None:
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 2\n'
            'owner = "test"\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            'required_roots = ["skills"]\n\n'
            '[[skill]]\n'
            'name = "demo"\n'
            'priority = 10\n'
            'subject = "demo"\n'
            'operation = "govern"\n'
            'authority = "primary"\n'
            'lifecycle = "active"\n'
            'may_coactivate = []\n'
            'supports = []\n'
            'excludes = []\n'
            'intent_tokens = ["demo"]\n'
            'path_globs = ["skills/**"]\n'
            'pre_reads = ["skills/demo/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n'
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_skill_opportunity_report_classifies_routing_and_decay_meta_signals(
    tmp_path: Path,
) -> None:
    _write_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        'Routing correction: wrong skill triggered. Stale skill reference drift remains.',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['meta_skill_kind'] for row in rows] == ['evaluate', 'lifecycle']
