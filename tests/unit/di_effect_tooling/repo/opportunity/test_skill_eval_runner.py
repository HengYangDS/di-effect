"""Tests for skill-eval CLI runner failure behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.opportunity.cli.command as opportunity_command
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _write_clean_demo_skill(tmp_path: Path) -> None:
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
    (skill_root / 'agents' / 'interface.yaml.meta.toml').write_text(
        (
            '# Sidecar metadata for interface.yaml\n'
            'owner = "architecture-committee"\n'
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
        encoding='utf-8',
    )


# ============================================================================
# Tests
# ============================================================================


def test_skill_eval_runner_fails_on_contract_level_findings(tmp_path: Path, monkeypatch) -> None:
    _write_clean_demo_skill(tmp_path)
    (tmp_path / 'skills' / 'demo' / 'eval.yaml').write_text(
        (
            'eval:\n'
            '  version: 2\n'
            '  skill: demo\n'
            '  cases:\n'
            '    - id: should-trigger\n'
            '      kind: positive_activation\n'
            '      prompt: "Validate skill discovery."\n'
            '      expected_skills: ["demo"]\n'
            '      acceptance: ["demo skill activates"]\n'
        ),
        encoding='utf-8',
    )
    monkeypatch.setattr(opportunity_command, 'repo_root', lambda: tmp_path)

    exit_code = opportunity_command._run_skill_eval(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/eval_report.json'),
            markdown_output=Path('var/artifacts/skills/eval_report.md'),
            check=False,
            fail_on_findings=True,
        )
    )

    assert exit_code == 1


def test_skill_eval_runner_can_fail_on_findings(tmp_path: Path, monkeypatch) -> None:
    _write_clean_demo_skill(tmp_path)
    (tmp_path / 'skills' / 'demo' / 'eval.yaml').write_text(
        (
            'eval:\n'
            '  version: 1\n'
            '  skill: demo\n'
            '  cases:\n'
            '    - id: should-trigger\n'
            '      kind: positive_activation\n'
            '      prompt: "Validate skill discovery."\n'
            '      expected_skills: ["missing-skill"]\n'
        ),
        encoding='utf-8',
    )
    monkeypatch.setattr(opportunity_command, 'repo_root', lambda: tmp_path)

    exit_code = opportunity_command._run_skill_eval(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/eval_report.json'),
            markdown_output=Path('var/artifacts/skills/eval_report.md'),
            check=False,
            fail_on_findings=True,
        )
    )

    assert exit_code == 1
    assert (tmp_path / 'var' / 'artifacts' / 'skills' / 'eval_report.json').is_file()
