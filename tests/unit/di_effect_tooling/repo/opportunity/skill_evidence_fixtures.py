"""Shared fixtures for skill evidence opportunity tests."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def write_demo_skill(tmp_path: Path, *, skill_name: str = 'demo') -> None:
    """Write a minimal governed skill fixture."""
    skill_root = tmp_path / 'skills' / skill_name
    (skill_root / 'agents').mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            f'name: {skill_name}\n'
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
            f'  default_prompt: "Use ${skill_name} to validate skill evidence."\n'
        ),
        encoding='utf-8',
    )
    write_toml_text_file(
        skill_root / 'agents' / 'interface.yaml.meta.toml',
        (
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
    )


def write_skill_contract(tmp_path: Path, *, skill_name: str = 'demo') -> None:
    """Write a minimal activation contract fixture for one skill."""
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 2\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            'required_roots = ["skills"]\n\n'
            '[[skill]]\n'
            f'name = "{skill_name}"\n'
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
            f'pre_reads = ["skills/{skill_name}/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n'
        ),
    )
