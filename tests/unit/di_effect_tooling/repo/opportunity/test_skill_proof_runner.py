"""Tests for skill-proof CLI runner failure behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
import yaml

import di_effect_tooling.repo.opportunity.cli.command as opportunity_command
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._toml import write_toml_text_file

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
    write_toml_text_file(
        skill_root / 'agents' / 'interface.yaml.meta.toml',
        (
            '# Sidecar metadata for interface.yaml\n'
            'owner = "architecture-committee"\n'
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
    )


def _write_demo_behavior_proofs(
    tmp_path: Path,
    text: str,
    *,
    encoding: str = 'utf-8',
) -> None:
    payload = yaml.safe_load(text) or {}
    proof_payload = payload.get('proof') or {}
    proof_root = tmp_path / '.config' / 'tooling' / 'repo'
    proof_root.mkdir(parents=True, exist_ok=True)
    (proof_root / 'skill_proofs.yaml').write_text(
        yaml.safe_dump(
            {
                'version': proof_payload.get('version', 1),
                'suites': {
                    'demo': {
                        'purpose': proof_payload.get('purpose', 'Test demo skill behavior.'),
                        'cases': proof_payload.get('cases', []),
                    }
                },
            },
            sort_keys=False,
        ),
        encoding=encoding,
    )


# ============================================================================
# Tests
# ============================================================================


def test_skill_proof_runner_fails_on_suite_level_findings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_demo_behavior_proofs(
        tmp_path,
        (
            'proof:\n'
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

    exit_code = opportunity_command._run_skill_proof(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/proof_report.json'),
            markdown_output=Path('var/artifacts/skills/proof_report.md'),
            check=False,
            fail_on_findings=True,
        )
    )

    assert exit_code == 1


def test_skill_proof_runner_can_fail_on_findings(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_demo_behavior_proofs(
        tmp_path,
        (
            'proof:\n'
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

    exit_code = opportunity_command._run_skill_proof(
        RuntimeNamespace(
            skills_root=Path('skills'),
            output=Path('var/artifacts/skills/proof_report.json'),
            markdown_output=Path('var/artifacts/skills/proof_report.md'),
            check=False,
            fail_on_findings=True,
        )
    )

    assert exit_code == 1
    assert (tmp_path / 'var' / 'artifacts' / 'skills' / 'proof_report.json').is_file()
