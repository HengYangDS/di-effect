"""Tests for the aggregate opportunity command module."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import yaml

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from di_effect_tooling.repo.opportunity.cli.command import build_skill_proof_report
from di_effect_tooling.repo.opportunity.cli.command import render_skill_opportunity_markdown
from di_effect_tooling.repo.opportunity.cli.command import render_skill_proof_markdown
from di_effect_tooling.repo.opportunity.collaboration_hardening import (
    build_collaboration_hardening_report,
)
from di_effect_tooling.repo.opportunity.refactor import build_refactor_destructive_lane
from di_effect_tooling.repo.opportunity.refactor import build_refactor_opportunity_report
from di_effect_tooling.repo.opportunity.refactor import build_refactor_recommendation_report
from di_effect_tooling.repo.opportunity.refactor import render_refactor_opportunity_markdown
from di_effect_tooling.repo.opportunity.skill_proof.sync import build_skill_proof_task_projection
from di_effect_tooling.repo.runtime.command_plane_registry.resolution.lookup import (
    resolve_command_plane_command_spec_for_tool,
)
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
    _write_demo_interface_meta(tmp_path)


def _write_demo_interface_meta(
    tmp_path: Path,
    *,
    schema_ref: str = 'resources/schema/docos/skill-interface.schema.json',
) -> None:
    write_toml_text_file(
        tmp_path / 'skills' / 'demo' / 'agents' / 'interface.yaml.meta.toml',
        (
            '# Sidecar metadata for interface.yaml\n'
            'description = "Backend-neutral skill interface for demo skill."\n'
            'doc_type = "machine-config"\n'
            'last_validated = "2026-05-21"\n'
            f'schema_ref = "{schema_ref}"\n'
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


def _write_minimal_skill_contract(tmp_path: Path, *, path_globs: list[str]) -> None:
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True)
    path_globs_text = ''.join(f'  "{path_glob}",\n' for path_glob in path_globs)
    required_roots = sorted({path_glob.split('/', 1)[0] for path_glob in path_globs})
    required_roots_text = ', '.join(f'"{root}"' for root in required_roots)
    post_checks = ['test']
    if 'packages' in required_roots:
        post_checks = [
            'di-effect repo normalize module-layout --apply --changed-only',
            'di-effect repo check layout governed-python --changed-only',
            'di-effect repo check layout python-blank-lines --changed-only',
            'di-effect repo check layout module-layout --changed-only --no-cache',
            'test',
        ]
    post_checks_text = ', '.join(f'"{post_check}"' for post_check in post_checks)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 1\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            f'required_roots = [{required_roots_text}]\n\n'
            '[[skill]]\n'
            'name = "demo"\n'
            'priority = 10\n'
            'intent_tokens = ["demo"]\n'
            'path_globs = [\n'
            f'{path_globs_text}'
            ']\n'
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


def test_collaboration_hardening_command_plane_spec_is_registered() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.opportunity.collaboration-hardening')

    assert spec is not None
    assert spec.path == ('repo', 'opportunity', 'collaboration-hardening')
    assert spec.module == 'di_effect_tooling.repo.opportunity.cli.command'


def test_skill_proof_command_plane_spec_is_registered() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.opportunity.skill-proof')

    assert spec is not None
    assert spec.path == ('repo', 'opportunity', 'skill-proof')
    assert spec.module == 'di_effect_tooling.repo.opportunity.cli.command'


def test_skill_proof_sync_command_plane_spec_is_registered() -> None:
    spec = resolve_command_plane_command_spec_for_tool('repo.opportunity.skill-proof-sync')

    assert spec is not None
    assert spec.path == ('repo', 'opportunity', 'skill-proof-sync')
    assert spec.module == 'di_effect_tooling.repo.opportunity.cli.command'


def test_collaboration_hardening_report_skips_unrelated_changed_scope(tmp_path: Path) -> None:
    payload = build_collaboration_hardening_report(
        root=tmp_path,
        changed_paths=('openspec/specs/proof-lane-execution/spec.md',),
    )

    assert payload['summary'] == {'pass': 1, 'fixed': 0, 'open': 0, 'error': 0}
    assert payload['changed_scope_known'] is True
    assert payload['findings'][0]['id'] == 'changed_scope_skip'


def test_build_skill_opportunity_report_is_deterministic(tmp_path: Path) -> None:
    skills_root = tmp_path / 'skills'
    skill_root = skills_root / 'demo'
    skill_root.mkdir(parents=True)
    (skill_root / 'SKILL.md').write_text(
        '---\nname: demo\n---\nUse python -m scripts/demo.py\n',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['skills_root'] == 'skills'
    assert payload['opportunity_count'] == 4
    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == [
        'missing_description',
        'missing_interface',
        'missing_references_section',
        'stale_token',
    ]
    assert {row['path'] for row in rows} == {'skills/demo/SKILL.md'}


def test_build_skill_opportunity_report_catches_interface_identity_drift(tmp_path: Path) -> None:
    skills_root = tmp_path / 'skills'
    skill_root = skills_root / 'demo'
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
            '  default_prompt: "Use $other-skill"\n'
        ),
        encoding='utf-8',
    )
    _write_demo_interface_meta(tmp_path)

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == [
        'interface_prompt_mismatch',
        'interface_foreign_skill_token',
    ]


def test_build_skill_opportunity_report_requires_eval_for_meta_skill_guidance(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    skill_md = tmp_path / 'skills' / 'demo' / 'SKILL.md'
    skill_md.write_text(
        skill_md.read_text(encoding='utf-8')
        + '\nA retained meta skill needs trigger accuracy and negative control proof.\n',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['missing_skill_proof_suite']
    assert rows[0]['evidence'] == (".config/tooling/repo/skill_proofs.toml suite 'demo'")


def test_build_skill_opportunity_report_requires_trust_boundary_for_external_skills(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    skill_md = tmp_path / 'skills' / 'demo' / 'SKILL.md'
    skill_md.write_text(
        skill_md.read_text(encoding='utf-8')
        + '\nInstall an external skill from a GitHub repo path when the workflow needs it.\n',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == ['external_skill_without_trust_boundary']
    assert rows[0]['severity'] == 35
    assert rows[0]['evidence'] == (
        "SKILL.md mentions 'external skill' without provenance or trust boundary"
    )


def test_build_skill_opportunity_report_accepts_external_skill_trust_boundary(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    skill_md = tmp_path / 'skills' / 'demo' / 'SKILL.md'
    skill_md.write_text(
        skill_md.read_text(encoding='utf-8')
        + (
            '\nInstall an external skill from a GitHub repo path only after provenance, '
            'pinned revision, trusted source review, and approval are recorded.\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['opportunity_count'] == 0
    assert payload['opportunities'] == []


def test_build_skill_opportunity_report_validates_skill_proof_suite(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_demo_behavior_proofs(
        tmp_path,
        (
            'proof:\n'
            '  version: 2\n'
            '  skill: other\n'
            '  cases:\n'
            '    - id: should-trigger\n'
            '      kind: positive_activation\n'
            '      prompt: "Improve the skill portfolio from evidence."\n'
            '    - id: should-not-trigger\n'
            '      kind: negative_activation\n'
            '      prompt: "Summarize a normal README."\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert [row['issue'] for row in rows] == [
        'proof_version_mismatch',
        'proof_missing_required_case_kind',
        'proof_case_missing_expected_skill',
        'proof_case_missing_forbidden_skill',
        'proof_case_missing_validation',
    ]
    assert {row['path'] for row in rows} == {'.config/tooling/repo/skill_proofs.toml'}
    assert rows[1]['evidence'].endswith(
        '.config/tooling/repo/skill_proofs.toml proof suite missing required kind(s): '
        'boundary_activation'
    )


def test_build_skill_opportunity_report_accepts_clean_skill_proof_suite(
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
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['opportunity_count'] == 0
    assert payload['opportunities'] == []


def test_build_skill_proof_report_scores_clean_proof_suite(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(tmp_path, path_globs=['skills/**'])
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
            '      expected_pre_reads: ["skills/demo/SKILL.md"]\n'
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

    assert (
        payload['summary'].items()
        >= {
            'suite_count': 1,
            'case_count': 4,
            'pass': 4,
            'warn': 0,
            'fail': 0,
            'finding_count': 0,
            'failing_finding_count': 0,
            'warning_finding_count': 0,
            'composition_case_count': 0,
            'composition_case_pass_count': 0,
            'conflict_resolution_case_count': 0,
            'primary_owner_conflict_count': 0,
            'retired_name_residue_count': 0,
            'skill_count': 1,
            'covered_skill_count': 1,
            'coverage_required_count': 0,
            'coverage_recommended_count': 0,
            'coverage_optional_count': 0,
            'coverage_gap_count': 0,
        }.items()
    )
    assert payload['findings'] == []
    assert payload['coverage'] == [
        {
            'skill': 'demo',
            'status': 'covered',
            'has_proof_suite': True,
            'required_reasons': [],
            'recommended_reasons': ['governed_path_scope'],
            'evidence': 'skills/demo/SKILL.md',
        }
    ]
    markdown = render_skill_proof_markdown(payload)
    assert '- Primary-authority conflicts: 0' in markdown
    retired_label = 'Primary-' + ''.join(('own', 'er')) + ' conflicts'
    assert retired_label not in markdown
    assert '| `demo` | `should-trigger` | positive_activation | pass | 0 |' in markdown
    assert '| `demo` | covered |  | governed_path_scope | skills/demo/SKILL.md |' in markdown
    assert '## Relation Coverage' in markdown


def test_build_skill_proof_report_reports_static_failures(tmp_path: Path) -> None:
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
            '      expected_pre_reads: ["skills/demo/missing.md"]\n'
            '    - id: should-close\n'
            '      kind: closure_validation\n'
            '      prompt: "Validate the updated skill."\n'
            '      validation_commands: ["python -m scripts/demo.py"]\n'
        ),
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert (
        payload['summary'].items()
        >= {
            'suite_count': 1,
            'case_count': 2,
            'pass': 0,
            'warn': 0,
            'fail': 2,
            'finding_count': 7,
            'failing_finding_count': 5,
            'warning_finding_count': 2,
            'composition_case_count': 0,
            'composition_case_pass_count': 0,
            'conflict_resolution_case_count': 0,
            'primary_owner_conflict_count': 0,
            'retired_name_residue_count': 0,
            'skill_count': 1,
            'covered_skill_count': 1,
            'coverage_required_count': 0,
            'coverage_recommended_count': 0,
            'coverage_optional_count': 0,
            'coverage_gap_count': 0,
        }.items()
    )
    findings = payload['findings']
    assert isinstance(findings, list)
    assert {finding['check'] for finding in findings} == {
        'proof_missing_required_case_kind',
        'proof_case_command_unresolved',
        'proof_case_missing_acceptance',
        'proof_case_missing_expected_skill',
        'proof_case_missing_pre_read',
        'proof_case_unknown_skill',
    }
    required_kind_findings = [
        finding for finding in findings if finding['check'] == 'proof_missing_required_case_kind'
    ]
    assert required_kind_findings == [
        {
            'id': 'demo:proof_missing_required_case_kind',
            'skill': 'demo',
            'case_id': '',
            'status': 'fail',
            'check': 'proof_missing_required_case_kind',
            'message': (
                'proof suite cases must include required kind(s): '
                'negative_activation, boundary_activation'
            ),
            'evidence': '.config/tooling/repo/skill_proofs.toml',
        }
    ]


def test_build_skill_proof_report_recommends_high_impact_coverage(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(
        tmp_path,
        path_globs=['packages/**'],
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert (
        payload['summary'].items()
        >= {
            'suite_count': 0,
            'case_count': 0,
            'pass': 0,
            'warn': 0,
            'fail': 0,
            'finding_count': 1,
            'failing_finding_count': 0,
            'warning_finding_count': 1,
            'composition_case_count': 0,
            'composition_case_pass_count': 0,
            'conflict_resolution_case_count': 0,
            'primary_owner_conflict_count': 0,
            'retired_name_residue_count': 0,
            'skill_count': 1,
            'covered_skill_count': 0,
            'coverage_required_count': 0,
            'coverage_recommended_count': 1,
            'coverage_optional_count': 0,
            'coverage_gap_count': 1,
        }.items()
    )
    assert payload['coverage'] == [
        {
            'skill': 'demo',
            'status': 'recommended',
            'has_proof_suite': False,
            'required_reasons': [],
            'recommended_reasons': ['governed_path_scope', 'high_validation_blast_radius'],
            'evidence': 'skills/demo/SKILL.md',
        }
    ]
    assert payload['findings'] == [
        {
            'id': 'demo:coverage:proof_coverage_recommended',
            'skill': 'demo',
            'case_id': '',
            'status': 'warn',
            'check': 'proof_coverage_recommended',
            'message': ('high-impact skill should add skill proof coverage when next edited'),
            'evidence': 'skills/demo/SKILL.md',
        }
    ]


def test_build_skill_proof_report_requires_proof_coverage(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    skill_md = tmp_path / 'skills' / 'demo' / 'SKILL.md'
    skill_md.write_text(
        skill_md.read_text(encoding='utf-8')
        + '\nThis meta skill needs trigger accuracy and negative control proof.\n',
        encoding='utf-8',
    )

    payload = build_skill_proof_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['summary']['coverage_required_count'] == 1
    assert payload['summary']['failing_finding_count'] == 1
    assert payload['coverage'][0]['status'] == 'required'
    assert payload['findings'] == [
        {
            'id': 'demo:coverage:proof_coverage_required',
            'skill': 'demo',
            'case_id': '',
            'status': 'fail',
            'check': 'proof_coverage_required',
            'message': 'skill-proof guidance requires proof coverage',
            'evidence': 'skills/demo/SKILL.md',
        }
    ]


def test_build_skill_proof_task_projection_projects_coverage_findings() -> None:
    payload = build_skill_proof_task_projection(
        {
            'coverage': [
                {
                    'skill': 'demo',
                    'status': 'recommended',
                    'required_reasons': [],
                    'recommended_reasons': ['governed_path_scope'],
                }
            ],
            'findings': [
                {
                    'id': 'demo:coverage:proof_coverage_recommended',
                    'skill': 'demo',
                    'status': 'warn',
                    'check': 'proof_coverage_recommended',
                    'message': (
                        'high-impact skill should add skill proof coverage when next edited'
                    ),
                    'evidence': 'skills/demo/SKILL.md',
                },
                {
                    'id': 'demo:case:proof_case_missing_acceptance',
                    'skill': 'demo',
                    'status': 'warn',
                    'check': 'proof_case_missing_acceptance',
                    'message': 'case should include acceptance criteria',
                    'evidence': '.config/tooling/repo/skill_proofs.toml',
                },
            ],
        },
        provider='control_plane',
    )

    assert payload == {
        'version': 1,
        'provider': 'control_plane',
        'task_count': 1,
        'tasks': [
            {
                'id': 'skill-proof-coverage:demo:coverage:proof_coverage_recommended',
                'title': 'demo: add skill proof coverage (recommended)',
                'provider': 'control_plane',
                'state': 'planned',
                'source_finding': 'demo:coverage:proof_coverage_recommended',
                'skill': 'demo',
                'check': 'proof_coverage_recommended',
                'severity': 25,
                'evidence': 'skills/demo/SKILL.md',
                'category': 'skill_proof_coverage',
                'coverage_status': 'recommended',
                'required_reasons': [],
                'recommended_reasons': ['governed_path_scope'],
            }
        ],
    }


def test_build_skill_opportunity_report_mines_unknown_skill_evidence(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(tmp_path, path_globs=['skills/**'])
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'assumptions.json').write_text(
        '{"note": "User correction: missing skill: data-platform. Use $di-effect-data-platform."}',
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:di-effect-data-platform:unmapped_skill_invocation',
            'skill': 'candidate:di-effect-data-platform',
            'issue': 'unmapped_skill_invocation',
            'severity': 45,
            'evidence': (
                '1 evidence source(s) mention unknown skill $di-effect-data-platform: '
                'var/evidence/run-1/assumptions.json'
            ),
            'category': 'evidence_new_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/assumptions.json'],
        }
    ]


def test_build_skill_opportunity_report_requires_repeated_uncovered_path_evidence(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(tmp_path, path_globs=['skills/**'])
    for run_id in ('run-1', 'run-2'):
        evidence_root = tmp_path / 'var' / 'evidence' / run_id
        evidence_root.mkdir(parents=True)
        (evidence_root / 'notes.md').write_text(
            'Repeated routing miss for docs/new-surface.md during closeout.',
            encoding='utf-8',
        )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'candidate:path:docs-new-surface.md:uncovered_path_evidence',
            'skill': 'candidate:path:docs/new-surface.md',
            'issue': 'uncovered_path_evidence',
            'severity': 30,
            'evidence': (
                '2 evidence source(s) mention uncovered path docs/new-surface.md: '
                'var/evidence/run-1/notes.md, var/evidence/run-2/notes.md'
            ),
            'category': 'evidence_contract_gap',
            'source_count': 2,
            'sources': ['var/evidence/run-1/notes.md', 'var/evidence/run-2/notes.md'],
        }
    ]


def test_build_skill_opportunity_report_ignores_runtime_var_paths_in_evidence(
    tmp_path: Path,
) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(tmp_path, path_globs=['skills/**'])
    for run_id in ('run-1', 'run-2'):
        evidence_root = tmp_path / 'var' / 'evidence' / run_id
        evidence_root.mkdir(parents=True)
        (evidence_root / 'notes.md').write_text(
            (
                'Runtime evidence mentions var/evidence/quant-research-workcell and '
                'var/reports/compliance/format-compliance.json during local analysis.'
            ),
            encoding='utf-8',
        )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    assert payload['opportunity_count'] == 0
    assert payload['opportunities'] == []


def test_build_skill_opportunity_report_classifies_meta_skill_evidence(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_minimal_skill_contract(tmp_path, path_globs=['skills/**'])
    evidence_root = tmp_path / 'var' / 'evidence' / 'run-1'
    evidence_root.mkdir(parents=True)
    (evidence_root / 'notes.md').write_text(
        (
            'Need meta skill: skill-proof-harness.\n'
            'Repeated skill composition and trigger accuracy misses in fresh-agent validation.'
        ),
        encoding='utf-8',
    )

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert rows == [
        {
            'id': 'di-effect-skill-portfolio-governance:meta_skill_evidence:compose',
            'skill': 'di-effect-skill-portfolio-governance',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal compose: '
                'var/evidence/run-1/notes.md'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'meta_skill_kind': 'compose',
        },
        {
            'id': 'di-effect-skill-portfolio-governance:meta_skill_evidence:evaluate',
            'skill': 'di-effect-skill-portfolio-governance',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal evaluate: '
                'var/evidence/run-1/notes.md'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'meta_skill_kind': 'evaluate',
        },
        {
            'id': 'di-effect-skill-portfolio-governance:meta_skill_evidence:skill-proof-harness',
            'skill': 'di-effect-skill-portfolio-governance',
            'issue': 'meta_skill_evidence',
            'severity': 50,
            'evidence': (
                '1 evidence source(s) mention meta-skill signal skill-proof-harness: '
                'var/evidence/run-1/notes.md'
            ),
            'category': 'evidence_meta_skill',
            'source_count': 1,
            'sources': ['var/evidence/run-1/notes.md'],
            'meta_skill_kind': 'skill-proof-harness',
        },
    ]


def test_render_skill_opportunity_markdown_escapes_table_cells() -> None:
    markdown = render_skill_opportunity_markdown(
        {
            'opportunities': [
                {
                    'skill': 'demo',
                    'issue': 'a|b',
                    'severity': 10,
                    'evidence': 'x|y',
                }
            ],
        }
    )

    assert '| `demo` | a\\|b | 10 | x\\|y |' in markdown


def test_refactor_opportunity_report_covers_global_lanes(tmp_path: Path) -> None:
    long_test = '\n'.join(['def test_demo():', '    assert True'] * 260) + '\n'
    policy_text = '\n'.join(
        [
            'def _shared_helper():',
            '    return None',
            'def run():',
            '    return run_local_prepared_command({}, runner=lambda _: 0)',
            'def report():',
            '    return emit_structured_check_report("title", ())',
        ]
    )
    for index in range(4):
        path = tmp_path / 'packages' / 'demo' / f'helper_{index}.py'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('def _shared_helper():\n    return None\n', encoding='utf-8')
    test_path = tmp_path / 'tests' / 'unit' / 'test_large.py'
    test_path.parent.mkdir(parents=True, exist_ok=True)
    test_path.write_text(long_test, encoding='utf-8')
    policy_root = tmp_path / 'packages' / 'demo' / 'repo' / 'policy'
    policy_root.mkdir(parents=True, exist_ok=True)
    for index in range(3):
        (policy_root / f'cli_{index}.py').write_text(policy_text, encoding='utf-8')

    payload = build_refactor_opportunity_report(tmp_path)

    assert payload['scanned_files'] == 8
    rows = payload['opportunities']
    assert isinstance(rows, list)
    assert {row['kind'] for row in rows} >= {
        'large_file',
        'repeated_private_helper',
        'repeated_private_helper_shape',
        'policy_cli_lifecycle',
    }
    assert payload['lane_counts']


def test_refactor_reports_project_recommendations_and_lane_markdown(tmp_path: Path) -> None:
    path = tmp_path / 'tests' / 'unit' / 'test_large.py'
    path.parent.mkdir(parents=True)
    path.write_text('\n'.join(['def test_demo():', '    assert True'] * 260), encoding='utf-8')
    opportunities = build_refactor_opportunity_report(tmp_path)

    recommendations = build_refactor_recommendation_report(opportunities)
    lane = build_refactor_destructive_lane(opportunities)
    markdown = render_refactor_opportunity_markdown(opportunities)

    assert recommendations['recommendation_count'] >= 1
    assert lane['stage_count'] >= 1
    assert '| `tests` | `large_file` |' in markdown
