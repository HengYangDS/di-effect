"""Tests for the agent harness status report projection."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

import di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.status_report as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
from di_effect_stdlib.io.text import read_text
from tests._factories import write_text_fixture

# ============================================================================
# Test Data
# ============================================================================

_SURFACE_IDS = (
    'tao',
    'agent-entrypoints',
    'active-directives',
    'openspec',
    'skills',
    'mcp',
    'control-plane',
    'task-worktrees',
    'proof-lanes',
    'chronicle',
    'machine-manifests',
    'completion-claims',
)
_EXPECTED_MAP_SCHEMA_VERSION = 4
_EXPECTED_REPORT_SCHEMA_VERSION = 13

# ============================================================================
# Private Helpers
# ============================================================================


def _write_authority_files(root: Path) -> None:
    write_text_fixture(root / 'system' / 'tao.md', '# Tao\n\nTao is NOT:\n')
    write_text_fixture(root / 'docs' / 'studies' / 'README.md', '# Studies\n')
    write_text_fixture(
        root / 'openspec' / 'specs' / 'agent-surface-contracts' / 'spec.md',
        '# Agent Surface Contracts\n\n'
        '### Requirement: Agent Harness Surface Maps Stay Bounded To Tao Layers\n',
    )
    write_text_fixture(
        root / 'docs' / 'studies' / 'dossiers' / 'agent-harness-surface-map.md',
        '# Agent Harness Surface Map Dossier\n\n'
        '## Conversation Coverage Ledger\n\n'
        '## First-Principles Completeness Tests\n\n'
        '## Destructive Option Set\n\n'
        '## Open Questions\n\n'
        '## Review Triggers\n',
    )
    write_text_fixture(
        root
        / 'tests'
        / 'unit'
        / 'di_effect_tooling'
        / 'repo'
        / 'policy'
        / 'checks'
        / 'surfaces'
        / 'governance'
        / 'test_agent_harness.py',
        'def test_feedback_loop_contract() -> None:\n    assert True\n',
    )


def _valid_payload() -> dict[str, object]:
    return {
        'schema_version': _EXPECTED_MAP_SCHEMA_VERSION,
        'last_updated': '2026-06-05',
        'authority': {
            'source_text': 'system/tao.md',
            'normative_authority_ref': 'openspec/specs/agent-surface-contracts/spec.md',
            'analysis_dossier': 'docs/studies/dossiers/agent-harness-surface-map.md',
        },
        'thesis': (
            'An agent harness is the composed operating membrane. '
            'It is not a new lifecycle authority.'
        ),
        'tao_chain': [
            'tao',
            'subject',
            'contract',
            'ir',
            'transition',
            'inscription',
            'chronicle',
            'evolve',
        ],
        'surface_families': [_surface_family(surface_id) for surface_id in _SURFACE_IDS],
        'external_reference_models': [
            _external_reference('openspec-upstream', 'reference only'),
            _external_reference('github-spec-kit', 'external evidence only'),
            _external_reference('superpowers', 'do not import as authority'),
            _external_reference('mcp', 'not a lifecycle authority'),
        ],
        'conversation_constraints': [
            _constraint_row('best-practice-research'),
            _constraint_row('current-repo-grounding'),
            _constraint_row('tao-first-principles'),
            _constraint_row('creative-destructive-design'),
            _constraint_row('named-harness-analogues'),
            _constraint_row('implementation-and-closeout'),
        ],
        'completeness_tests': [
            _test_row('not-one-surface'),
            _test_row('authority-not-flattened'),
            _test_row('prior-claim-bounded'),
            _test_row('repo-change-bounded'),
        ],
        'coverage_findings': [
            _coverage_finding('coverage-wide-harness'),
            _coverage_finding('gap-no-single-harness-map'),
            _coverage_finding('next-chronicle-claim-binding'),
            _coverage_finding('next-harness-doctor'),
            _coverage_finding('gap-no-test-first-feedback-loop'),
        ],
        'maintenance_questions': [
            _maintenance_question('status-report-artifact-posture'),
            _maintenance_question('strong-claim-chronicle-evidence'),
            _maintenance_question('generated-map-source'),
        ],
        'review_triggers': [
            _review_trigger('new-harness-surface'),
            _review_trigger('harness-improvement-claim'),
            _review_trigger('completion-defect-recurrence'),
            _review_trigger('dirty-handoff-worktree-residue'),
        ],
        'feedback_loops': [
            _feedback_loop('test-first-feedback-loop'),
        ],
        'residue_status': [
            _residue(
                'wide-harness-coverage-principle',
                status='accepted',
                source_finding_ids=['coverage-wide-harness'],
            ),
            _residue(
                'agent-harness-surface-map',
                status='closed',
                source_finding_ids=['gap-no-single-harness-map'],
            ),
            _residue(
                'chronicle-bound-completion-claims',
                status='closed',
                source_finding_ids=['next-chronicle-claim-binding'],
            ),
            _residue(
                'agent-harness-doctor',
                status='closed',
                source_finding_ids=['next-harness-doctor'],
            ),
            _residue('agent-harness-residue-status', status='closed', source_finding_ids=[]),
            _residue('generated-harness-status-report', status='open', source_finding_ids=[]),
            _residue('external-vocabulary-drift-guard', status='open', source_finding_ids=[]),
            _residue(
                'test-first-feedback-loop-contract',
                status='closed',
                source_finding_ids=['gap-no-test-first-feedback-loop'],
            ),
        ],
    }


def _surface_family(surface_id: str) -> dict[str, object]:
    paths = ['system/tao.md']
    if surface_id == 'chronicle':
        paths = ['var/system/chronicle.jsonl', 'system/tao.md']
    return {
        'id': surface_id,
        'name': surface_id,
        'tao_layer': 'contract',
        'axis': 'normative',
        'role': 'role',
        'canonical_paths': paths,
        'proof_lane_refs': [
            (
                'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/'
                'test_agent_harness.py'
            )
        ],
        'must_not_own': ['neighboring authority'],
        'gap': 'gap',
    }


def _external_reference(reference_id: str, decision: str) -> dict[str, object]:
    return {
        'id': reference_id,
        'name': reference_id,
        'reference_url': f'https://example.com/{reference_id}',
        'observed_date': '2026-06-05',
        'observed_pattern': 'pattern',
        'repo_decision': decision,
        'mechanism_facets': ['spec-change-lifecycle'],
        'repo_projection_refs': ['surface_families'],
    }


def _constraint_row(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'constraint': row_id,
        'covered_by': ['surface_families'],
        'proof_refs': ['docs/studies/dossiers/agent-harness-surface-map.md'],
    }


def _coverage_finding(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'finding': row_id,
        'status': 'accepted',
        'proof_refs': ['docs/studies/dossiers/agent-harness-surface-map.md'],
    }


def _maintenance_question(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'question': row_id,
        'status': 'unresolved',
        'owner_surface': 'machine-manifests',
        'opened_date': '2026-06-05',
        'review_cadence': 'on-trigger',
        'decision_surface': 'OpenSpec',
        'rationale': row_id,
    }


def _decided_maintenance_question(row_id: str) -> dict[str, object]:
    row = _maintenance_question(row_id)
    row.update(
        {
            'status': 'decided',
            'decision_date': '2026-06-05',
            'proof_refs': [
                'system/tao.md',
                'openspec/specs/agent-surface-contracts/spec.md',
            ],
        }
    )
    return row


def _deferred_maintenance_question(row_id: str) -> dict[str, object]:
    row = _maintenance_question(row_id)
    row.update(
        {
            'status': 'deferred',
            'revisit_trigger': 'Revisit when the machine map gains a second governed source.',
            'review_trigger_refs': ['new-harness-surface', 'harness-improvement-claim'],
            'proof_refs': [
                'system/tao.md',
                'openspec/specs/agent-surface-contracts/spec.md',
            ],
        }
    )
    return row


def _review_trigger(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'trigger': row_id,
        'required_action': row_id,
        'owner_surface': 'machine-manifests',
        'feedback_loop_refs': ['test-first-feedback-loop'],
        'proof_refs': ['docs/studies/dossiers/agent-harness-surface-map.md'],
    }


def _feedback_loop(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'intent': 'Write a failing executable expectation before behavior implementation.',
        'failure_signal': 'A focused unit or OpenSpec validation fails for the missing contract.',
        'implementation_response': 'Apply the minimum production change that makes the signal pass.',
        'refactor_signal': 'Refactor only after green when duplication or boundary pressure remains.',
        'proof_refs': [
            'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py',
            'openspec/specs/agent-surface-contracts/spec.md',
        ],
    }


def _test_row(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'question': row_id,
        'expected_answer': 'No. This must stay bounded.',
        'proof_refs': ['docs/studies/dossiers/agent-harness-surface-map.md'],
    }


def _residue(
    row_id: str,
    *,
    status: str,
    source_finding_ids: list[str],
) -> dict[str, object]:
    row = {
        'id': row_id,
        'status': status,
        'owner_surface': 'machine-manifests',
        'source_finding_ids': source_finding_ids,
        'summary': row_id,
    }
    if status in {'accepted', 'closed'}:
        row['proof_refs'] = ['system/tao.md']
    if status == 'open':
        row['next_action'] = f'Continue {row_id}.'
    return row


def _write_valid_repo(root: Path, payload: dict[str, object] | None = None) -> None:
    _write_authority_files(root)
    write_json_mapping(
        root / module.MAP_REL_PATH,
        _valid_payload() if payload is None else payload,
        ensure_parent=True,
        sort_keys=False,
    )


# ============================================================================
# Tests
# ============================================================================


def test_agent_harness_status_spec_schema_mentions_match_report_schema() -> None:
    repo_root = Path(__file__).resolve().parents[8]
    spec_text = read_text(
        repo_root / 'openspec' / 'specs' / 'agent-surface-contracts' / 'spec.md',
        encoding='utf-8',
    )
    schema_mentions = set(
        re.findall(r'JSON report schema version MUST be `(?P<version>\d+)`', spec_text)
    )

    assert schema_mentions == {str(module.REPORT_SCHEMA_VERSION)}


def test_agent_harness_map_spec_schema_mentions_match_map_schema() -> None:
    repo_root = Path(__file__).resolve().parents[8]
    spec_text = read_text(
        repo_root / 'openspec' / 'specs' / 'agent-surface-contracts' / 'spec.md',
        encoding='utf-8',
    )
    schema_mentions = set(
        re.findall(r'agent harness map schema version MUST be `(?P<version>\d+)`', spec_text)
    )

    assert schema_mentions == {str(_EXPECTED_MAP_SCHEMA_VERSION)}


def test_build_agent_harness_status_report_projects_open_residue(tmp_path: Path) -> None:
    _write_valid_repo(tmp_path)

    report = module.build_agent_harness_status_report(tmp_path)

    assert report['schema_version'] == _EXPECTED_REPORT_SCHEMA_VERSION
    assert report['map_schema_version'] == _EXPECTED_MAP_SCHEMA_VERSION
    assert report['status'] == module.REPORT_STATUS_OPEN_RESIDUE
    assert report['source_map_ref'] == 'docs/_meta/agent_harness_surface_map.json'
    assert report['map_last_updated'] == '2026-06-05'
    assert report['thesis'] == (
        'An agent harness is the composed operating membrane. It is not a new lifecycle authority.'
    )
    assert report['tao_chain'] == (
        'tao',
        'subject',
        'contract',
        'ir',
        'transition',
        'inscription',
        'chronicle',
        'evolve',
    )
    assert report['summary']['surface_family_count'] == 12
    assert report['summary']['conversation_constraint_count'] == 6
    assert report['summary']['completeness_test_count'] == 4
    assert report['summary']['coverage_finding_count'] == 5
    assert report['summary']['maintenance_question_count'] == 3
    assert report['summary']['external_reference_count'] == 4
    assert report['summary']['unresolved_maintenance_question_count'] == 3
    assert report['summary']['decided_maintenance_question_count'] == 0
    assert report['summary']['deferred_maintenance_question_count'] == 0
    assert report['summary']['review_trigger_count'] == 4
    assert report['summary']['feedback_loop_count'] == 1
    assert report['summary']['surface_proof_lane_ref_count'] == 12
    assert report['summary']['open_residue_count'] == 2
    assert report['validation_issues'] == ()
    assert report['surface_families'][0] == {
        'id': 'tao',
        'tao_layer': 'contract',
        'axis': 'normative',
        'role': 'role',
        'canonical_paths': ('system/tao.md',),
        'proof_lane_refs': (
            'tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/'
            'test_agent_harness.py',
        ),
        'must_not_own': ('neighboring authority',),
        'gap': 'gap',
    }
    assert [item['id'] for item in report['maintenance_questions']] == [
        'status-report-artifact-posture',
        'strong-claim-chronicle-evidence',
        'generated-map-source',
    ]
    assert [item['id'] for item in report['external_reference_models']] == [
        'openspec-upstream',
        'github-spec-kit',
        'superpowers',
        'mcp',
    ]
    assert report['external_reference_models'][0]['mechanism_facets'] == ('spec-change-lifecycle',)
    assert report['external_reference_models'][0]['repo_projection_refs'] == ('surface_families',)
    assert [item['id'] for item in report['conversation_constraints']] == [
        'best-practice-research',
        'current-repo-grounding',
        'tao-first-principles',
        'creative-destructive-design',
        'named-harness-analogues',
        'implementation-and-closeout',
    ]
    assert report['conversation_constraints'][0]['covered_by'] == ('surface_families',)
    assert report['conversation_constraints'][0]['proof_refs'] == (
        'docs/studies/dossiers/agent-harness-surface-map.md',
    )
    assert [item['id'] for item in report['completeness_tests']] == [
        'not-one-surface',
        'authority-not-flattened',
        'prior-claim-bounded',
        'repo-change-bounded',
    ]
    assert report['completeness_tests'][0]['expected_answer'].startswith('No.')
    assert report['completeness_tests'][0]['proof_refs'] == (
        'docs/studies/dossiers/agent-harness-surface-map.md',
    )
    assert [item['id'] for item in report['coverage_findings']] == [
        'coverage-wide-harness',
        'gap-no-single-harness-map',
        'next-chronicle-claim-binding',
        'next-harness-doctor',
        'gap-no-test-first-feedback-loop',
    ]
    assert report['coverage_findings'][0]['status'] == 'accepted'
    assert report['coverage_findings'][0]['proof_refs'] == (
        'docs/studies/dossiers/agent-harness-surface-map.md',
    )
    assert report['maintenance_questions'][0]['owner_surface'] == 'machine-manifests'
    assert report['maintenance_questions'][0]['opened_date'] == '2026-06-05'
    assert report['maintenance_questions'][0]['review_cadence'] == 'on-trigger'
    assert [item['id'] for item in report['review_triggers']] == [
        'new-harness-surface',
        'harness-improvement-claim',
        'completion-defect-recurrence',
        'dirty-handoff-worktree-residue',
    ]
    assert report['review_triggers'][0]['owner_surface'] == 'machine-manifests'
    assert report['review_triggers'][0]['feedback_loop_refs'] == ('test-first-feedback-loop',)
    assert report['review_triggers'][0]['proof_refs'] == (
        'docs/studies/dossiers/agent-harness-surface-map.md',
    )
    assert [item['id'] for item in report['feedback_loops']] == ['test-first-feedback-loop']
    assert report['feedback_loops'][0]['failure_signal'].startswith('A focused unit')
    assert [item['id'] for item in report['open_residue']] == [
        'generated-harness-status-report',
        'external-vocabulary-drift-guard',
    ]


def test_build_agent_harness_status_report_projects_external_mechanism_coverage(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    references = list(payload['external_reference_models'])
    references[0] = {
        **references[0],
        'mechanism_facets': ['spec-change-lifecycle', 'task-decomposition'],
        'repo_projection_refs': ['surface_families', 'feedback_loops'],
    }
    references[1] = {
        **references[1],
        'mechanism_facets': ['spec-change-lifecycle'],
        'repo_projection_refs': ['surface_families'],
    }
    references[2] = {
        **references[2],
        'mechanism_facets': ['skills-methods', 'quality-feedback-loop'],
        'repo_projection_refs': ['surface_families', 'feedback_loops'],
    }
    references[3] = {
        **references[3],
        'mechanism_facets': ['adapter-membrane'],
        'repo_projection_refs': ['surface_families'],
    }
    payload['external_reference_models'] = references
    _write_valid_repo(tmp_path, payload)

    report = module.build_agent_harness_status_report(tmp_path)

    assert report['schema_version'] == _EXPECTED_REPORT_SCHEMA_VERSION
    assert report['summary']['external_mechanism_facet_count'] == 5
    assert report['external_mechanism_coverage'] == (
        {
            'facet': 'adapter-membrane',
            'external_reference_ids': ('mcp',),
            'repo_projection_refs': ('surface_families',),
        },
        {
            'facet': 'quality-feedback-loop',
            'external_reference_ids': ('superpowers',),
            'repo_projection_refs': ('feedback_loops', 'surface_families'),
        },
        {
            'facet': 'skills-methods',
            'external_reference_ids': ('superpowers',),
            'repo_projection_refs': ('feedback_loops', 'surface_families'),
        },
        {
            'facet': 'spec-change-lifecycle',
            'external_reference_ids': ('github-spec-kit', 'openspec-upstream'),
            'repo_projection_refs': ('feedback_loops', 'surface_families'),
        },
        {
            'facet': 'task-decomposition',
            'external_reference_ids': ('openspec-upstream',),
            'repo_projection_refs': ('feedback_loops', 'surface_families'),
        },
    )


def test_build_agent_harness_status_report_reports_closed_when_no_open_residue(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['residue_status'] = [
        _residue(
            str(item['id']),
            status='closed',
            source_finding_ids=list(item.get('source_finding_ids', [])),
        )
        for item in payload['residue_status']
    ]
    _write_valid_repo(tmp_path, payload)

    report = module.build_agent_harness_status_report(tmp_path)

    assert report['status'] == module.REPORT_STATUS_CLOSED
    assert report['summary']['open_residue_count'] == 0
    assert report['summary']['maintenance_question_count'] == 3
    assert report['summary']['unresolved_maintenance_question_count'] == 3
    assert report['summary']['decided_maintenance_question_count'] == 0
    assert report['summary']['deferred_maintenance_question_count'] == 0
    assert report['summary']['review_trigger_count'] == 4
    assert report['summary']['feedback_loop_count'] == 1
    assert report['open_residue'] == ()


def test_build_agent_harness_status_report_projects_decided_maintenance_question(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['maintenance_questions'][1] = _decided_maintenance_question(
        'strong-claim-chronicle-evidence'
    )
    _write_valid_repo(tmp_path, payload)

    report = module.build_agent_harness_status_report(tmp_path)

    question = report['maintenance_questions'][1]
    assert report['summary']['maintenance_question_count'] == 3
    assert report['summary']['unresolved_maintenance_question_count'] == 2
    assert report['summary']['decided_maintenance_question_count'] == 1
    assert report['summary']['deferred_maintenance_question_count'] == 0
    assert question['id'] == 'strong-claim-chronicle-evidence'
    assert question['status'] == 'decided'
    assert question['decision_date'] == '2026-06-05'
    assert question['proof_refs'] == (
        'system/tao.md',
        'openspec/specs/agent-surface-contracts/spec.md',
    )


def test_build_agent_harness_status_report_projects_deferred_maintenance_question(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['maintenance_questions'][2] = _deferred_maintenance_question('generated-map-source')
    _write_valid_repo(tmp_path, payload)

    report = module.build_agent_harness_status_report(tmp_path)

    question = report['maintenance_questions'][2]
    assert report['summary']['maintenance_question_count'] == 3
    assert report['summary']['unresolved_maintenance_question_count'] == 2
    assert report['summary']['decided_maintenance_question_count'] == 0
    assert report['summary']['deferred_maintenance_question_count'] == 1
    assert question['id'] == 'generated-map-source'
    assert question['status'] == 'deferred'
    assert (
        question['revisit_trigger']
        == 'Revisit when the machine map gains a second governed source.'
    )
    assert question['review_trigger_refs'] == ('new-harness-surface', 'harness-improvement-claim')
    assert question['proof_refs'] == (
        'system/tao.md',
        'openspec/specs/agent-surface-contracts/spec.md',
    )


def test_build_agent_harness_status_report_reports_invalid_missing_map(tmp_path: Path) -> None:
    report = module.build_agent_harness_status_report(tmp_path)

    assert report['status'] == module.REPORT_STATUS_INVALID
    assert report['summary']['validation_issue_count'] == 1
    assert report['summary']['conversation_constraint_count'] == 0
    assert report['summary']['completeness_test_count'] == 0
    assert report['summary']['coverage_finding_count'] == 0
    assert report['summary']['unresolved_maintenance_question_count'] == 0
    assert report['summary']['decided_maintenance_question_count'] == 0
    assert report['summary']['deferred_maintenance_question_count'] == 0
    assert report['surface_families'] == ()
    assert report['external_reference_models'] == ()
    assert report['conversation_constraints'] == ()
    assert report['completeness_tests'] == ()
    assert report['coverage_findings'] == ()
    assert report['maintenance_questions'] == ()
    assert report['review_triggers'] == ()
    assert report['feedback_loops'] == ()
