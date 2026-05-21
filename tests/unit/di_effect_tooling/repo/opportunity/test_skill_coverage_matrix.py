"""Tests for skill coverage matrix projection."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.opportunity.cli.command import build_skill_opportunity_report
from di_effect_tooling.repo.opportunity.skill_coverage_matrix import (
    render_skill_coverage_matrix_markdown_lines,
)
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
            'description: Demo skill. Use when validating skill coverage matrix.\n'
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
            '  default_prompt: "Use $demo to validate skill coverage matrix."\n'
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


def _write_skill_contract(tmp_path: Path) -> None:
    (tmp_path / 'README.md').write_text('# Demo\n', encoding='utf-8')
    policy_root = tmp_path / '.config' / 'tooling' / 'repo'
    policy_root.mkdir(parents=True)
    write_toml_text_file(
        policy_root / 'skill_activation_contracts.toml',
        (
            '[meta]\n'
            'version = 1\n'
            'owner = "test"\n'
            'updated = "2026-05-21"\n\n'
            '[coverage]\n'
            'required_roots = ["skills"]\n'
            'required_paths = ["README.md"]\n\n'
            '[[skill]]\n'
            'name = "demo"\n'
            'priority = 10\n'
            'subject = "demo-subject"\n'
            'operation = "govern"\n'
            'authority = "primary"\n'
            'lifecycle = "active"\n'
            'intent_tokens = ["demo"]\n'
            'path_globs = ["skills/**", "README.md"]\n'
            'pre_reads = ["skills/demo/SKILL.md"]\n'
            'during_rules = ["keep demo aligned"]\n'
            'post_checks = ["pytest"]\n'
            'broadcast_targets = ["knowledge"]\n'
            'closure_artifacts = ["demo evidence"]\n'
            'may_coactivate = []\n'
            'supports = []\n'
            'excludes = []\n'
        ),
    )


# ============================================================================
# Tests
# ============================================================================


def test_build_skill_opportunity_report_projects_coverage_matrix(tmp_path: Path) -> None:
    _write_clean_demo_skill(tmp_path)
    _write_skill_contract(tmp_path)

    payload = build_skill_opportunity_report(root=tmp_path, skills_root=Path('skills'))

    matrix = payload['coverage_matrix']
    assert isinstance(matrix, dict)
    assert matrix['summary'] == {
        'skill_count': 1,
        'primary_subject_count': 1,
        'primary_skill_count': 1,
        'action_skill_count': 0,
        'proof_suite_count': 0,
        'required_scope_count': 2,
        'covered_required_scope_count': 2,
        'uncovered_required_scope_count': 0,
    }
    assert matrix['skills'] == [
        {
            'skill': 'demo',
            'subject': 'demo-subject',
            'operation': 'govern',
            'authority': 'primary',
            'lifecycle': 'active',
            'priority': 10,
            'intent_tokens': ['demo'],
            'path_glob_count': 2,
            'may_coactivate': [],
            'supports': [],
            'excludes': [],
            'has_interface': True,
            'reference_count': 0,
            'has_proof_suite': False,
        }
    ]
    assert matrix['required_scope'] == [
        {
            'kind': 'root',
            'path': 'skills',
            'matched_skills': ['demo'],
            'covered': True,
        },
        {
            'kind': 'path',
            'path': 'README.md',
            'matched_skills': ['demo'],
            'covered': True,
        },
    ]


def test_render_skill_coverage_matrix_markdown_lines() -> None:
    lines = render_skill_coverage_matrix_markdown_lines(
        {
            'skills': [
                {
                    'skill': 'demo',
                    'subject': 'demo-subject',
                    'authority': 'primary',
                    'operation': 'govern',
                    'path_glob_count': 2,
                    'has_proof_suite': True,
                    'reference_count': 0,
                }
            ],
            'required_scope': [
                {
                    'kind': 'root',
                    'path': 'skills',
                    'covered': True,
                    'matched_skills': ['demo'],
                }
            ],
        }
    )
    markdown = '\n'.join(lines)

    assert '## Coverage Matrix' in markdown
    assert '| `demo` | `demo-subject` | primary | govern | 2 | yes | 0 |' in markdown
    assert '| root | `skills` | yes | `demo` |' in markdown
