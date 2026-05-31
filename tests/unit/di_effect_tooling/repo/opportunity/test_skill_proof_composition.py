"""Tests for skill portfolio composition and activation-contract opportunity reporting."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import yaml

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from di_effect_tooling.repo.opportunity.cli.command import build_skill_proof_report
from tests._toml import write_toml_mapping_file
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_clean_skill(tmp_path: Path, skill_name: str) -> None:
    skill_root = tmp_path / 'skills' / skill_name
    (skill_root / 'agents').mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            f'name: {skill_name}\n'
            f'description: Test skill {skill_name}. Use when validating skill discovery.\n'
            '---\n\n'
            f'# {skill_name}\n\n'
            '## References\n\n'
            'No bundled references.\n'
        ),
        encoding='utf-8',
    )
    (skill_root / 'agents' / 'interface.yaml').write_text(
        (
            'interface:\n'
            f'  display_name: "{skill_name}"\n'
            '  short_description: "Test skill"\n'
            f'  default_prompt: "Use ${skill_name} to validate skill discovery."\n'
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


def _write_clean_demo_skill(tmp_path: Path) -> None:
    _write_clean_skill(tmp_path, 'demo')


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


def _write_minimal_skill_contract(tmp_path: Path) -> None:
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True, exist_ok=True)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 1\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            'required_roots = ["skills"]\n\n'
            '[[skill]]\n'
            'name = "demo"\n'
            'priority = 10\n'
            'intent_tokens = ["demo"]\n'
            'path_globs = ["skills/**"]\n'
            'pre_reads = ["skills/demo/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n'
        ),
    )


def _write_v2_demo_skill_contract(
    tmp_path: Path,
    *,
    subject_fields: bool = True,
    post_checks: Sequence[str] = ('test',),
) -> None:
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True, exist_ok=True)
    subject_text = (
        'subject = "demo"\noperation = "govern"\nauthority = "primary"\nlifecycle = "active"\n'
        if subject_fields
        else ''
    )
    post_checks_text = ', '.join(f'"{item}"' for item in post_checks)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 2\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            'required_roots = ["skills"]\n\n'
            '[[skill]]\n'
            'name = "demo"\n'
            'priority = 10\n'
            f'{subject_text}'
            'may_coactivate = []\n'
            'supports = []\n'
            'excludes = []\n'
            'intent_tokens = ["demo"]\n'
            'path_globs = ["skills/demo/**"]\n'
            'pre_reads = ["skills/demo/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            f'post_checks = [{post_checks_text}]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n'
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_skill_opportunity_report_projects_activation_contract_issues(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_v2_demo_skill_contract(tmp_path, subject_fields=False)

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['subject_contract'] * 4
    assert {row['category'] for row in rows} == {'portfolio_contract'}
    assert {row['path'] for row in rows} == {'.config/tooling/repo/skill_activation_contracts.toml'}
    assert all(row['severity'] == 40 for row in rows)


def test_build_skill_opportunity_report_validates_composition_proof_cases(
    tmp_path: Path,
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
            '      expected_skills: ["demo"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["di-effect repo opportunity skill-scan --check"]\n'
            '    - id: should-compose\n'
            '      kind: composition_activation\n'
            '      prompt: "Implement code and diagnose failing quality gates."\n'
            '    - id: should-resolve-conflict\n'
            '      kind: conflict_resolution\n'
            '      prompt: "Resolve overlapping skill triggers."\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == [
        'proof_case_missing_primary_skill',
        'proof_case_missing_supporting_skill',
        'proof_case_missing_primary_skill',
    ]


def test_build_skill_opportunity_report_flags_weak_relation_proof_strength(
    tmp_path: Path,
) -> None:
    _write_clean_skill(tmp_path, 'demo')
    _write_clean_skill(tmp_path, 'helper')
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
            '      expected_skills: ["demo"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["di-effect repo opportunity skill-scan --check"]\n'
            '    - id: weak-compose\n'
            '      kind: composition_activation\n'
            '      prompt: "Use the helper workflow with demo evidence."\n'
            '      expected_primary_skill: helper\n'
            '      expected_supporting_skills: ["demo"]\n'
            '      acceptance: ["helper handles the workflow"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == [
        'proof_case_primary_suite_mismatch',
        'proof_case_weak_relation_acceptance',
    ]


def test_build_skill_proof_report_counts_composition_and_conflict_cases(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(tmp_path)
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
            '      expected_skills: ["demo"]\n'
            '      acceptance: ["demo skill activates"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["demo skill stays inactive"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["neighboring workflow stays outside demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["di-effect repo opportunity skill-scan --check"]\n'
            '      acceptance: ["skill scan is clean"]\n'
            '    - id: should-compose\n'
            '      kind: composition_activation\n'
            '      prompt: "Implement code and diagnose failing quality gates."\n'
            '      expected_primary_skill: demo\n'
            '      expected_supporting_skills: ["demo"]\n'
            '      acceptance: ["composition primary skill is explicit"]\n'
            '    - id: should-resolve-conflict\n'
            '      kind: conflict_resolution\n'
            '      prompt: "Resolve overlapping skill triggers."\n'
            '      expected_primary_skill: demo\n'
            '      acceptance: ["primary skill resolves conflict"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['case_count'] == 6
    assert payload['summary']['pass'] == 6
    assert payload['summary']['composition_case_count'] == 1
    assert payload['summary']['composition_case_pass_count'] == 1
    assert payload['summary']['conflict_resolution_case_count'] == 1
    assert payload['findings'] == []


def test_build_skill_proof_report_fails_for_weak_relation_proof_strength(
    tmp_path: Path,
) -> None:
    _write_clean_skill(tmp_path, 'demo')
    _write_clean_skill(tmp_path, 'helper')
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
            '      expected_skills: ["demo"]\n'
            '      acceptance: ["demo skill activates"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["demo skill stays inactive"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["neighboring workflow stays outside demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["di-effect repo opportunity skill-scan --check"]\n'
            '      acceptance: ["skill scan is clean"]\n'
            '    - id: weak-compose\n'
            '      kind: composition_activation\n'
            '      prompt: "Use the helper workflow with demo evidence."\n'
            '      expected_primary_skill: helper\n'
            '      expected_supporting_skills: ["demo"]\n'
            '      acceptance: ["helper handles the workflow"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['warn'] == 0
    assert payload['summary']['fail'] == 1
    assert payload['summary']['failing_finding_count'] == 1
    assert payload['summary']['warning_finding_count'] == 1
    assert [finding['check'] for finding in payload['findings']] == [
        'proof_case_primary_suite_mismatch',
        'proof_case_weak_relation_acceptance',
    ]
    assert [finding['status'] for finding in payload['findings']] == ['warn', 'fail']


def test_build_skill_proof_report_flags_missing_post_check_command_coverage(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_v2_demo_skill_contract(
        tmp_path,
        post_checks=(
            'di-effect repo opportunity skill-scan --check',
            'run di-effect repo opportunity skill-proof --check --fail-on-findings after changes',
        ),
    )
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
            '      expected_skills: ["demo"]\n'
            '      acceptance: ["demo skill activates"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["demo skill stays inactive"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["neighboring workflow stays outside demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["di-effect repo opportunity skill-scan --check"]\n'
            '      acceptance: ["skill scan is clean"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert [finding['check'] for finding in payload['findings']] == [
        'proof_missing_post_check_command'
    ]
    assert payload['summary']['failing_finding_count'] == 1
    assert 'di-effect repo opportunity skill-proof' in payload['findings'][0]['message']


def test_build_skill_opportunity_report_flags_missing_post_check_command_coverage(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_v2_demo_skill_contract(
        tmp_path,
        post_checks=(
            'di-effect repo opportunity skill-scan --check',
            'di-effect repo opportunity skill-proof --check --fail-on-findings',
        ),
    )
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
            '      expected_skills: ["demo"]\n'
            '      acceptance: ["demo skill activates"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["demo skill stays inactive"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["neighboring workflow stays outside demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["di-effect repo opportunity skill-scan --check"]\n'
            '      acceptance: ["skill scan is clean"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['proof_missing_post_check_command']
    assert 'di-effect repo opportunity skill-proof' in rows[0]['evidence']


def test_build_skill_proof_report_accepts_post_check_command_coverage(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_v2_demo_skill_contract(
        tmp_path,
        post_checks=(
            'run di-effect repo opportunity skill-scan --check after skill edits',
            'run di-effect repo opportunity skill-proof --check --fail-on-findings after proofs',
        ),
    )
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
            '      expected_skills: ["demo"]\n'
            '      acceptance: ["demo skill activates"]\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["demo skill stays inactive"]\n'
            '    - id: should-route-boundary\n'
            '      kind: boundary_activation\n'
            '      prompt: "Should a neighboring workflow use another skill?"\n'
            '      forbidden_skills: ["demo"]\n'
            '      acceptance: ["neighboring workflow stays outside demo"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands:\n'
            '        - di-effect repo opportunity skill-scan --check\n'
            '        - di-effect repo opportunity skill-proof --check --fail-on-findings\n'
            '      acceptance: ["skill gates are clean"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['findings'] == []
