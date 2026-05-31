"""Tests for skill proof relation coverage projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.repo.opportunity.cli.command import build_skill_proof_report
from di_effect_tooling.repo.opportunity.skill_proof.sync import build_skill_proof_task_projection
from tests._toml import write_toml_text_file

# ============================================================================
# Private Helpers
# ============================================================================


def _write_skill(tmp_path: Path, skill_name: str) -> None:
    skill_root = tmp_path / 'skills' / skill_name
    (skill_root / 'agents').mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        (
            '---\n'
            f'name: {skill_name}\n'
            f'description: Test skill {skill_name}. Use when validating relation coverage.\n'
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
            f'  default_prompt: "Use ${skill_name} to validate relation coverage."\n'
        ),
        encoding='utf-8',
    )
    write_toml_text_file(
        skill_root / 'agents' / 'interface.yaml.meta.toml',
        (
            'description = "Backend-neutral skill interface for test skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            'schema_ref = "resources/schema/docos/skill-interface.schema.json"\n'
        ),
    )


def _write_relation_contract(tmp_path: Path) -> None:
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
            'name = "di-effect-parent"\n'
            'priority = 10\n'
            'subject = "parent"\n'
            'operation = "govern"\n'
            'authority = "primary"\n'
            'lifecycle = "active"\n'
            'may_coactivate = ["di-effect-action"]\n'
            'supports = []\n'
            'excludes = []\n'
            'intent_tokens = ["parent"]\n'
            'path_globs = ["skills/di-effect-parent/**"]\n'
            'pre_reads = ["skills/di-effect-parent/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n\n'
            '[[skill]]\n'
            'name = "di-effect-action"\n'
            'priority = 20\n'
            'subject = "parent-action"\n'
            'operation = "apply"\n'
            'authority = "action"\n'
            'lifecycle = "active"\n'
            'may_coactivate = ["di-effect-parent"]\n'
            'supports = ["di-effect-parent"]\n'
            'excludes = []\n'
            'intent_tokens = ["action"]\n'
            'path_globs = ["skills/di-effect-action/**"]\n'
            'pre_reads = ["skills/di-effect-action/SKILL.md"]\n'
            'during_rules = ["test"]\n'
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n'
        ),
    )


def _write_proof_suites(tmp_path: Path, *, include_relation_case: bool) -> None:
    proof_root = tmp_path / '.config' / 'tooling' / 'repo'
    proof_root.mkdir(parents=True, exist_ok=True)
    relation_case = (
        '\n'
        '[[suites.di-effect-parent.cases]]\n'
        'id = "action-supports-parent"\n'
        'kind = "composition_activation"\n'
        'prompt = "Use the parent workflow with the action helper."\n'
        'expected_primary_skill = "di-effect-parent"\n'
        'expected_supporting_skills = ["di-effect-action"]\n'
        'acceptance = ["parent primary skill uses action as the supporting relation"]\n'
        if include_relation_case
        else ''
    )
    write_toml_text_file(
        proof_root / 'skill_proofs.toml',
        (
            'version = 1\n\n'
            '[suites.di-effect-parent]\n'
            'purpose = "Test parent proof suite."\n\n'
            '[[suites.di-effect-parent.cases]]\n'
            'id = "parent-positive"\n'
            'kind = "positive_activation"\n'
            'prompt = "Use the parent workflow."\n'
            'expected_skills = ["di-effect-parent"]\n'
            'acceptance = ["parent activates"]\n\n'
            '[[suites.di-effect-parent.cases]]\n'
            'id = "parent-negative"\n'
            'kind = "negative_activation"\n'
            'prompt = "Use only the action workflow."\n'
            'forbidden_skills = ["di-effect-parent"]\n'
            'expected_skills = ["di-effect-action"]\n'
            'acceptance = ["parent stays inactive"]\n\n'
            '[[suites.di-effect-parent.cases]]\n'
            'id = "parent-boundary"\n'
            'kind = "boundary_activation"\n'
            'prompt = "Use the action boundary."\n'
            'expected_skills = ["di-effect-action"]\n'
            'forbidden_skills = ["di-effect-parent"]\n'
            'acceptance = ["boundary routes to action"]\n\n'
            '[[suites.di-effect-parent.cases]]\n'
            'id = "parent-close"\n'
            'kind = "closure_validation"\n'
            'prompt = "Validate relation coverage."\n'
            'validation_commands = ["di-effect repo opportunity skill-scan --check"]\n'
            'acceptance = ["command resolves"]\n'
            f'{relation_case}'
            '\n[suites.di-effect-action]\n'
            'purpose = "Test action proof suite."\n\n'
            '[[suites.di-effect-action.cases]]\n'
            'id = "action-positive"\n'
            'kind = "positive_activation"\n'
            'prompt = "Use the action workflow."\n'
            'expected_skills = ["di-effect-action"]\n'
            'acceptance = ["action activates"]\n\n'
            '[[suites.di-effect-action.cases]]\n'
            'id = "action-negative"\n'
            'kind = "negative_activation"\n'
            'prompt = "Use only the parent workflow."\n'
            'forbidden_skills = ["di-effect-action"]\n'
            'expected_skills = ["di-effect-parent"]\n'
            'acceptance = ["action stays inactive"]\n\n'
            '[[suites.di-effect-action.cases]]\n'
            'id = "action-boundary"\n'
            'kind = "boundary_activation"\n'
            'prompt = "Use the parent boundary."\n'
            'expected_skills = ["di-effect-parent"]\n'
            'forbidden_skills = ["di-effect-action"]\n'
            'acceptance = ["boundary routes to parent"]\n\n'
            '[[suites.di-effect-action.cases]]\n'
            'id = "action-close"\n'
            'kind = "closure_validation"\n'
            'prompt = "Validate relation coverage."\n'
            'validation_commands = ["di-effect repo opportunity skill-scan --check"]\n'
            'acceptance = ["command resolves"]\n'
        ),
        encoding='utf-8',
    )


def _write_fixture(tmp_path: Path, *, include_relation_case: bool) -> None:
    _write_skill(tmp_path, 'di-effect-parent')
    _write_skill(tmp_path, 'di-effect-action')
    _write_relation_contract(tmp_path)
    _write_proof_suites(tmp_path, include_relation_case=include_relation_case)


# ============================================================================
# Tests
# ============================================================================


def test_skill_proof_report_warns_for_unproved_support_relation(tmp_path: Path) -> None:
    _write_fixture(tmp_path, include_relation_case=False)

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['required_relation_count'] == 1
    assert payload['summary']['required_relation_uncovered_count'] == 1
    assert payload['summary']['warning_finding_count'] == 1
    assert payload['relation_coverage'] == [
        {
            'relation': 'may_coactivate',
            'source_skill': 'di-effect-action',
            'target_skill': 'di-effect-parent',
            'status': 'uncovered',
            'proof_priority': 'optional',
            'recommendation_reasons': [],
            'proof_cases': [],
            'evidence': '.config/tooling/repo/skill_activation_contracts.toml',
        },
        {
            'relation': 'supports',
            'source_skill': 'di-effect-action',
            'target_skill': 'di-effect-parent',
            'status': 'uncovered',
            'proof_priority': 'required',
            'recommendation_reasons': [],
            'proof_cases': [],
            'evidence': '.config/tooling/repo/skill_activation_contracts.toml',
        },
    ]
    assert [finding['check'] for finding in payload['findings']] == ['proof_relation_uncovered']
    assert payload['findings'][0]['id'] == (
        'di-effect-action:relation:supports:di-effect-parent:proof_relation_uncovered'
    )
    assert payload['findings'][0]['relation'] == 'supports'
    assert payload['findings'][0]['target_skill'] == 'di-effect-parent'


def test_skill_proof_report_covers_support_relation_from_composition_case(
    tmp_path: Path,
) -> None:
    _write_fixture(tmp_path, include_relation_case=True)

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['required_relation_count'] == 1
    assert payload['summary']['required_relation_uncovered_count'] == 0
    assert payload['summary']['warning_finding_count'] == 0
    assert payload['relation_coverage'] == [
        {
            'relation': 'may_coactivate',
            'source_skill': 'di-effect-action',
            'target_skill': 'di-effect-parent',
            'status': 'covered',
            'proof_priority': 'optional',
            'recommendation_reasons': [],
            'proof_cases': ['di-effect-parent:action-supports-parent'],
            'evidence': '.config/tooling/repo/skill_activation_contracts.toml',
        },
        {
            'relation': 'supports',
            'source_skill': 'di-effect-action',
            'target_skill': 'di-effect-parent',
            'status': 'covered',
            'proof_priority': 'required',
            'recommendation_reasons': [],
            'proof_cases': ['di-effect-parent:action-supports-parent'],
            'evidence': '.config/tooling/repo/skill_activation_contracts.toml',
        },
    ]


def test_skill_proof_report_ignores_nonpassing_relation_cases(tmp_path: Path) -> None:
    _write_fixture(tmp_path, include_relation_case=True)
    proof_path = tmp_path / '.config' / 'tooling' / 'repo' / 'skill_proofs.toml'
    write_toml_text_file(
        proof_path,
        read_text(proof_path, encoding='utf-8').replace(
            'acceptance = ["parent primary skill uses action as the supporting relation"]',
            'acceptance = ["parent handles the workflow"]',
        ),
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['required_relation_count'] == 1
    assert payload['summary']['required_relation_uncovered_count'] == 1
    assert payload['summary']['failing_finding_count'] == 1
    assert payload['relation_coverage'] == [
        {
            'relation': 'may_coactivate',
            'source_skill': 'di-effect-action',
            'target_skill': 'di-effect-parent',
            'status': 'uncovered',
            'proof_priority': 'optional',
            'recommendation_reasons': [],
            'proof_cases': [],
            'evidence': '.config/tooling/repo/skill_activation_contracts.toml',
        },
        {
            'relation': 'supports',
            'source_skill': 'di-effect-action',
            'target_skill': 'di-effect-parent',
            'status': 'uncovered',
            'proof_priority': 'required',
            'recommendation_reasons': [],
            'proof_cases': [],
            'evidence': '.config/tooling/repo/skill_activation_contracts.toml',
        },
    ]
    assert [finding['check'] for finding in payload['findings']] == [
        'proof_case_weak_relation_acceptance',
        'proof_relation_uncovered',
    ]
    assert [finding['status'] for finding in payload['findings']] == ['fail', 'warn']


def test_skill_proof_task_projection_projects_relation_findings(tmp_path: Path) -> None:
    _write_fixture(tmp_path, include_relation_case=False)
    report = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    payload = build_skill_proof_task_projection(report, provider='control_plane')

    assert payload == {
        'version': 1,
        'provider': 'control_plane',
        'task_count': 1,
        'tasks': [
            {
                'id': (
                    'skill-proof-relation:di-effect-action:relation:supports:'
                    'di-effect-parent:proof_relation_uncovered'
                ),
                'title': ('di-effect-action: add supports relation proof for di-effect-parent'),
                'provider': 'control_plane',
                'state': 'planned',
                'source_finding': (
                    'di-effect-action:relation:supports:di-effect-parent:proof_relation_uncovered'
                ),
                'skill': 'di-effect-action',
                'check': 'proof_relation_uncovered',
                'severity': 35,
                'evidence': '.config/tooling/repo/skill_proofs.toml',
                'category': 'skill_relation_proof_coverage',
                'relation': 'supports',
                'target_skill': 'di-effect-parent',
                'relation_status': 'uncovered',
                'relation_priority': 'required',
                'recommendation_reasons': [],
                'proof_cases': [],
            }
        ],
    }


def test_skill_proof_report_recommends_high_risk_may_coactivate_relation(
    tmp_path: Path,
) -> None:
    _write_fixture(tmp_path, include_relation_case=False)
    contract_path = tmp_path / '.config' / 'tooling' / 'repo' / 'skill_activation_contracts.toml'
    write_toml_text_file(
        contract_path,
        read_text(contract_path, encoding='utf-8').replace(
            'post_checks = ["test"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["test"]\n',
            'post_checks = ["one", "two", "three", "four"]\n'
            'broadcast_targets = ["guard", "coordinator"]\n'
            'closure_artifacts = ["test"]\n',
        ),
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['recommended_relation_count'] == 1
    assert payload['summary']['recommended_relation_uncovered_count'] == 1
    relation_row = payload['relation_coverage'][0]
    assert relation_row['relation'] == 'may_coactivate'
    assert relation_row['proof_priority'] == 'recommended'
    assert relation_row['recommendation_reasons'] == [
        'both_coordination_or_guard_broadcast',
        'both_high_validation_blast_radius',
        'both_governance_path_scope',
    ]
    assert payload['findings'][0]['check'] == 'proof_relation_recommended'
    assert payload['findings'][0]['status'] == 'warn'


def test_skill_proof_report_recommends_path_overlap_may_coactivate_relation(
    tmp_path: Path,
) -> None:
    _write_fixture(tmp_path, include_relation_case=False)
    contract_path = tmp_path / '.config' / 'tooling' / 'repo' / 'skill_activation_contracts.toml'
    write_toml_text_file(
        contract_path,
        read_text(contract_path, encoding='utf-8')
        .replace('supports = ["di-effect-parent"]', 'supports = []')
        .replace(
            'path_globs = ["skills/di-effect-action/**"]',
            'path_globs = ["skills/di-effect-parent/actions/**"]',
        ),
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['recommended_relation_count'] == 1
    assert payload['summary']['recommended_relation_uncovered_count'] == 1
    relation_row = payload['relation_coverage'][0]
    assert relation_row['relation'] == 'may_coactivate'
    assert relation_row['proof_priority'] == 'recommended'
    assert relation_row['recommendation_reasons'] == [
        'both_governance_path_scope',
        'overlapping_activation_paths',
    ]
    assert payload['findings'][0]['check'] == 'proof_relation_recommended'
    assert payload['findings'][0]['status'] == 'warn'


def test_skill_proof_report_covers_path_overlap_relation_from_composition_case(
    tmp_path: Path,
) -> None:
    _write_fixture(tmp_path, include_relation_case=True)
    contract_path = tmp_path / '.config' / 'tooling' / 'repo' / 'skill_activation_contracts.toml'
    write_toml_text_file(
        contract_path,
        read_text(contract_path, encoding='utf-8')
        .replace('supports = ["di-effect-parent"]', 'supports = []')
        .replace(
            'path_globs = ["skills/di-effect-action/**"]',
            'path_globs = ["skills/di-effect-parent/actions/**"]',
        ),
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['recommended_relation_count'] == 1
    assert payload['summary']['recommended_relation_uncovered_count'] == 0
    relation_row = payload['relation_coverage'][0]
    assert relation_row['status'] == 'covered'
    assert relation_row['proof_priority'] == 'recommended'
    assert relation_row['recommendation_reasons'] == [
        'both_governance_path_scope',
        'overlapping_activation_paths',
    ]
    assert relation_row['proof_cases'] == ['di-effect-parent:action-supports-parent']
    assert payload['summary']['warning_finding_count'] == 0
