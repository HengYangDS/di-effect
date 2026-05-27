"""Tests for skill-proof CLI runner failure behavior."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
import yaml

import di_effect_tooling.repo.opportunity.cli.command as opportunity_command
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from tests._toml import write_toml_mapping_file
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
    write_toml_mapping_file(
        proof_root / 'skill_proofs.toml',
        {
            'version': proof_payload.get('version', 1),
            'suites': {
                'demo': {
                    'purpose': proof_payload.get('purpose', 'Test demo skill behavior.'),
                    'cases': proof_payload.get('cases', []),
                }
            },
        },
        encoding=encoding,
    )


def _clean_demo_proofs_text(
    *,
    positive_case_id: str = 'should-trigger',
    purpose: str = 'Test demo skill behavior.',
) -> str:
    return (
        'proof:\n'
        '  version: 1\n'
        '  purpose: "' + purpose + '"\n'
        '  skill: demo\n'
        '  cases:\n'
        '    - id: ' + positive_case_id + '\n'
        '      kind: positive_activation\n'
        '      prompt: "Validate skill discovery."\n'
        '      expected_skills: ["demo"]\n'
        '      acceptance: ["demo skill activates"]\n'
        '    - id: should-not-trigger\n'
        '      kind: negative_activation\n'
        '      prompt: "Update unrelated package code."\n'
        '      forbidden_skills: ["demo"]\n'
        '      acceptance: ["demo skill stays silent"]\n'
        '    - id: boundary\n'
        '      kind: boundary_activation\n'
        '      prompt: "Mention demo as background context only."\n'
        '      expected_skills: ["demo"]\n'
        '      acceptance: ["boundary is explicit"]\n'
        '    - id: closure\n'
        '      kind: closure_validation\n'
        '      prompt: "Close out demo skill work."\n'
        '      expected_skills: ["demo"]\n'
        '      validation_commands:\n'
        '        - di-effect repo opportunity skill-proof --check --fail-on-findings\n'
        '      acceptance: ["proof report is checked"]\n'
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


def test_skill_scan_flags_existing_stale_skill_proof_projection(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_demo_behavior_proofs(tmp_path, _clean_demo_proofs_text())
    monkeypatch.setattr(opportunity_command, 'repo_root', lambda: tmp_path)
    args = RuntimeNamespace(
        skills_root=Path('skills'),
        output=Path('var/artifacts/skills/proof_report.json'),
        markdown_output=Path('var/artifacts/skills/proof_report.md'),
        check=False,
        fail_on_findings=False,
    )
    assert opportunity_command._run_skill_proof(args) == 0
    _write_demo_behavior_proofs(
        tmp_path,
        _clean_demo_proofs_text(positive_case_id='should-trigger-updated'),
    )

    payload = opportunity_command.build_skill_opportunity_report(
        root=tmp_path,
        skills_root=Path('skills'),
    )

    rows = payload['opportunities']
    row = next(row for row in rows if row.get('issue') == 'stale_skill_proof_projection')
    assert row['id'] == 'di-effect-skill-portfolio-governance:stale_projection:skill-proof-report'
    assert row['skill'] == 'di-effect-skill-portfolio-governance'
    assert row['severity'] == 35
    assert row['category'] == 'evidence_existing_skill'
    assert row['path'] == (
        'var/artifacts/skills/proof_report.json, var/artifacts/skills/proof_report.md'
    )
    assert 'Existing local skill-proof projection is stale' in str(row['evidence'])
    assert '`di-effect repo opportunity skill-proof`' in str(row['evidence'])


def test_skill_scan_ignores_missing_skill_proof_projection(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_demo_behavior_proofs(tmp_path, _clean_demo_proofs_text())

    payload = opportunity_command.build_skill_opportunity_report(
        root=tmp_path,
        skills_root=Path('skills'),
    )

    rows = payload['opportunities']
    assert not any(
        row.get('issue') == 'stale_skill_proof_projection' for row in rows if isinstance(row, dict)
    )
