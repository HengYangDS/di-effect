"""Tests for the agent harness surface-map policy check."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from copy import deepcopy
from pathlib import Path

import pytest

import di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.surface_map as module
from di_effect_stdlib.config.loaders.formats.json.write import write_json_mapping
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

# ============================================================================
# Private Helpers
# ============================================================================


def _write_authority_files(root: Path) -> None:
    write_text_fixture(
        root / 'AGENTS.md',
        '# Agents\n\nUse repo-local OpenSpec and MCP guidance from canonical surfaces.\n',
    )
    write_text_fixture(
        root / 'rules' / 'agents' / 'agents.md',
        '# Agent Rules\n\nUse tracked repo-local surfaces.\n',
    )
    write_text_fixture(
        root / 'rules' / 'agents' / 'directives' / 'active.md',
        '# Active Directives\n\nFollow the active repo directive.\n',
    )
    write_text_fixture(
        root / 'docs' / '_meta' / 'agent_directives' / 'command_plane_convergence.json',
        '{"directive": "command-plane convergence"}\n',
    )
    write_text_fixture(root / 'system' / 'tao.md', '# Tao\n\nTao is NOT:\n')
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
        '## Review Triggers\n\n'
        'Superpowers and Spec Kit are research evidence here.\n',
    )
    write_text_fixture(
        root / 'docs' / 'studies' / 'README.md',
        '# Studies\n\n'
        '| Dossier | Next transition |\n'
        '| --- | --- |\n'
        '| Agent Harness Surface Map | maintain the checked harness map |\n',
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
        'schema_version': module.MAP_SCHEMA_VERSION,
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
    if surface_id == 'agent-entrypoints':
        paths = ['AGENTS.md', 'rules/agents/agents.md']
    if surface_id == 'active-directives':
        paths = [
            'rules/agents/directives/active.md',
            'docs/_meta/agent_directives/command_plane_convergence.json',
        ]
    if surface_id == 'chronicle':
        paths = ['var/system/chronicle.jsonl', 'system/tao.md']
    return {
        'id': surface_id,
        'name': surface_id,
        'tao_layer': 'contract',
        'axis': 'normative',
        'role': 'role',
        'canonical_paths': paths,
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
    if status == 'rejected':
        row['rationale'] = f'Reject {row_id}.'
    return row


def _test_row(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'question': row_id,
        'expected_answer': 'No. This must stay bounded.',
        'proof_refs': ['docs/studies/dossiers/agent-harness-surface-map.md'],
    }


def _write_map(root: Path, payload: dict[str, object]) -> None:
    write_json_mapping(root / module.MAP_REL_PATH, payload, ensure_parent=True, sort_keys=False)


def _write_valid_repo(root: Path, payload: dict[str, object] | None = None) -> None:
    _write_authority_files(root)
    _write_map(root, _valid_payload() if payload is None else payload)


# ============================================================================
# Tests
# ============================================================================


def test_collect_agent_harness_surface_map_issues_accepts_valid_map(tmp_path: Path) -> None:
    _write_valid_repo(tmp_path)

    assert module.collect_agent_harness_surface_map_issues(tmp_path) == ()


def test_collect_agent_harness_surface_map_issues_flags_missing_surface(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['surface_families'] = [
        item for item in payload['surface_families'] if item['id'] != 'mcp'
    ]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert any("surface_families missing ids: ['mcp']" in issue for issue in issues)


def test_collect_agent_harness_surface_map_issues_flags_missing_non_runtime_path(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    first = deepcopy(payload['surface_families'][0])
    first['canonical_paths'] = ['docs/missing.md']
    payload['surface_families'][0] = first
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: surface_families[tao].'
        'canonical_paths missing path: docs/missing.md'
    ) in issues


def test_collect_agent_harness_surface_map_issues_allows_absent_runtime_var_path(
    tmp_path: Path,
) -> None:
    _write_valid_repo(tmp_path)

    assert not (tmp_path / 'var' / 'system' / 'chronicle.jsonl').exists()
    assert module.collect_agent_harness_surface_map_issues(tmp_path) == ()


def test_collect_agent_harness_surface_map_issues_flags_unbounded_external_reference(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    refs = list(payload['external_reference_models'])
    refs[0] = _external_reference('openspec-upstream', 'use as authority')
    payload['external_reference_models'] = refs
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'external_reference_models[openspec-upstream].repo_decision must keep the reference '
        'evidentiary or non-authoritative'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_external_reference_observed_date(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    refs = list(payload['external_reference_models'])
    ref = dict(refs[0])
    ref.pop('observed_date')
    refs[0] = ref
    payload['external_reference_models'] = refs
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'external_reference_models[openspec-upstream].observed_date must use YYYY-MM-DD'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_invalid_external_reference_observed_date(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    refs = list(payload['external_reference_models'])
    ref = dict(refs[0])
    ref['observed_date'] = 'June 5 2026'
    refs[0] = ref
    payload['external_reference_models'] = refs
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'external_reference_models[openspec-upstream].observed_date must use YYYY-MM-DD'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_invalid_last_updated(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['last_updated'] = '2026-99-99'
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert 'docs/_meta/agent_harness_surface_map.json: last_updated must use YYYY-MM-DD' in issues


def test_collect_agent_harness_surface_map_issues_flags_external_reference_after_map_date(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['last_updated'] = '2026-06-04'
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'external_reference_models[openspec-upstream].observed_date must not be later '
        'than last_updated'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_external_reference_content(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    refs = list(payload['external_reference_models'])
    ref = dict(refs[0])
    ref['observed_pattern'] = ''
    refs[0] = ref
    payload['external_reference_models'] = refs
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'external_reference_models[openspec-upstream].observed_pattern must be non-empty'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_conversation_constraint_without_coverage(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    constraints = list(payload['conversation_constraints'])
    constraint = dict(constraints[0])
    constraint['covered_by'] = []
    constraints[0] = constraint
    payload['conversation_constraints'] = constraints
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'conversation_constraints[best-practice-research].covered_by must be a non-empty list'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_unknown_conversation_coverage_ref(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    constraints = list(payload['conversation_constraints'])
    constraint = dict(constraints[0])
    constraint['covered_by'] = ['missing_map_field']
    constraints[0] = constraint
    payload['conversation_constraints'] = constraints
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'conversation_constraints[best-practice-research].covered_by references unknown map field: '
        'missing_map_field'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_completeness_question(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    tests = list(payload['completeness_tests'])
    test = dict(tests[0])
    test['question'] = ''
    tests[0] = test
    payload['completeness_tests'] = tests
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'completeness_tests[not-one-surface].question must be non-empty'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_coverage_finding_status(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    findings = list(payload['coverage_findings'])
    finding = dict(findings[0])
    finding['status'] = ''
    findings[0] = finding
    payload['coverage_findings'] = findings
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'coverage_findings[coverage-wide-harness].status must be non-empty'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_maintenance_question(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['maintenance_questions'] = [
        item for item in payload['maintenance_questions'] if item['id'] != 'generated-map-source'
    ]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: maintenance_questions missing ids: '
        "['generated-map-source']"
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_maintenance_question_content(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    questions = list(payload['maintenance_questions'])
    question = dict(questions[0])
    question['decision_surface'] = ''
    questions[0] = question
    payload['maintenance_questions'] = questions
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'maintenance_questions[status-report-artifact-posture].decision_surface must be non-empty'
    ) in issues


@pytest.mark.parametrize(
    ('mutation', 'expected_issue'),
    [
        (
            lambda question: question.__setitem__('owner_surface', 'unknown-surface'),
            'maintenance_questions[status-report-artifact-posture].owner_surface must reference '
            'a declared surface family',
        ),
        (
            lambda question: question.__setitem__('status', 'open'),
            'maintenance_questions[status-report-artifact-posture].status must be one of '
            "['decided', 'deferred', 'unresolved']",
        ),
        (
            lambda question: question.__setitem__('opened_date', 'June 5 2026'),
            'maintenance_questions[status-report-artifact-posture].opened_date must use YYYY-MM-DD',
        ),
        (
            lambda question: question.__setitem__('opened_date', '2026-06-06'),
            'maintenance_questions[status-report-artifact-posture].opened_date must not be '
            'later than last_updated',
        ),
        (
            lambda question: question.__setitem__('review_cadence', 'eventually'),
            'maintenance_questions[status-report-artifact-posture].review_cadence must be one of '
            "['on-closeout-claim', 'on-contract-change', 'on-trigger']",
        ),
    ],
)
def test_collect_agent_harness_surface_map_issues_flags_invalid_maintenance_question_metadata(
    tmp_path: Path,
    mutation: Callable[[dict[str, object]], object],
    expected_issue: str,
) -> None:
    payload = _valid_payload()
    questions = list(payload['maintenance_questions'])
    question = dict(questions[0])
    mutation(question)
    questions[0] = question
    payload['maintenance_questions'] = questions
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert f'docs/_meta/agent_harness_surface_map.json: {expected_issue}' in issues


def test_collect_agent_harness_surface_map_issues_accepts_decided_maintenance_question(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    questions = list(payload['maintenance_questions'])
    questions[1] = _decided_maintenance_question('strong-claim-chronicle-evidence')
    payload['maintenance_questions'] = questions
    _write_valid_repo(tmp_path, payload)

    assert module.collect_agent_harness_surface_map_issues(tmp_path) == ()


@pytest.mark.parametrize(
    ('mutation', 'expected_issue'),
    [
        (
            lambda question: question.pop('decision_date'),
            'maintenance_questions[strong-claim-chronicle-evidence].decision_date must use '
            'YYYY-MM-DD for decided maintenance questions',
        ),
        (
            lambda question: question.__setitem__('decision_date', '2026-06-04'),
            'maintenance_questions[strong-claim-chronicle-evidence].decision_date must not be '
            'before opened_date',
        ),
        (
            lambda question: question.__setitem__('proof_refs', []),
            'maintenance_questions[strong-claim-chronicle-evidence].proof_refs must be non-empty '
            'for decided maintenance questions',
        ),
        (
            lambda question: question.__setitem__('proof_refs', ['docs/missing.md']),
            'maintenance_questions[strong-claim-chronicle-evidence].proof_refs missing '
            'repository artifact: docs/missing.md',
        ),
    ],
)
def test_collect_agent_harness_surface_map_issues_flags_invalid_decided_question_proof(
    tmp_path: Path,
    mutation: Callable[[dict[str, object]], object],
    expected_issue: str,
) -> None:
    payload = _valid_payload()
    questions = list(payload['maintenance_questions'])
    question = _decided_maintenance_question('strong-claim-chronicle-evidence')
    mutation(question)
    questions[1] = question
    payload['maintenance_questions'] = questions
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert f'docs/_meta/agent_harness_surface_map.json: {expected_issue}' in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_review_trigger(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['review_triggers'] = [
        item for item in payload['review_triggers'] if item['id'] != 'completion-defect-recurrence'
    ]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: review_triggers missing ids: '
        "['completion-defect-recurrence']"
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_review_trigger_action(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    triggers = list(payload['review_triggers'])
    trigger = dict(triggers[0])
    trigger['required_action'] = ''
    triggers[0] = trigger
    payload['review_triggers'] = triggers
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'review_triggers[new-harness-surface].required_action must be non-empty'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_feedback_loop(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['feedback_loops'] = []
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: feedback_loops must be a non-empty list'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_required_feedback_loop(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['feedback_loops'] = [_feedback_loop('implementation-proof-loop')]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: feedback_loops missing ids: '
        "['test-first-feedback-loop']"
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_missing_feedback_loop_content(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    loop = dict(payload['feedback_loops'][0])
    loop['failure_signal'] = ''
    payload['feedback_loops'] = [loop]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'feedback_loops[test-first-feedback-loop].failure_signal must be non-empty'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_external_vocabulary_drift(
    tmp_path: Path,
) -> None:
    _write_valid_repo(tmp_path)
    write_text_fixture(
        tmp_path / 'rules' / 'agents' / 'agents.md',
        '# Agent Rules\n\nUse Spec Kit phases as repo authority.\n',
    )

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: external vocabulary drift in '
        "rules/agents/agents.md:3: external harness analogue 'Spec Kit' must stay "
        'in research evidence or OpenSpec rationale, not agent authority'
    ) in issues


def test_collect_agent_harness_surface_map_issues_allows_local_openspec_and_mcp_terms(
    tmp_path: Path,
) -> None:
    _write_valid_repo(tmp_path)
    write_text_fixture(
        tmp_path / 'rules' / 'agents' / 'agents.md',
        '# Agent Rules\n\nUse repo-local OpenSpec and MCP surfaces.\n',
    )

    assert module.collect_agent_harness_surface_map_issues(tmp_path) == ()


def test_collect_agent_harness_surface_map_issues_flags_missing_residue_status(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['residue_status'] = [
        item for item in payload['residue_status'] if item['id'] != 'agent-harness-residue-status'
    ]
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: residue_status missing ids: '
        "['agent-harness-residue-status']"
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_closed_residue_without_proof(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    residue = dict(payload['residue_status'][1])
    residue['proof_refs'] = []
    payload['residue_status'][1] = residue
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[agent-harness-surface-map].proof_refs must be non-empty '
        'for closed residue'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_open_residue_without_next_action(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    residue = dict(payload['residue_status'][5])
    residue.pop('next_action')
    payload['residue_status'][5] = residue
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[generated-harness-status-report].next_action must be non-empty '
        'for open residue'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_stale_research_phrase_for_settled_residue(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    payload['residue_status'][5] = _residue(
        'generated-harness-status-report',
        status='closed',
        source_finding_ids=[],
    )
    _write_valid_repo(tmp_path, payload)
    write_text_fixture(
        tmp_path / 'docs' / 'studies' / 'dossiers' / 'agent-harness-surface-map.md',
        '# Agent Harness Surface Map Dossier\n\n'
        '## Conversation Coverage Ledger\n\n'
        'Generated harness status remains future work.\n\n'
        '## First-Principles Completeness Tests\n\n'
        '## Destructive Option Set\n',
    )

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[generated-harness-status-report] is closed but '
        'docs/studies/dossiers/agent-harness-surface-map.md:5 preserves stale research phrase '
        "'Generated harness status remains future work.'"
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_stale_root_research_ledger_phrase(
    tmp_path: Path,
) -> None:
    _write_valid_repo(tmp_path)
    write_text_fixture(
        tmp_path / 'docs' / 'studies' / 'README.md',
        '# Studies\n\n'
        '| Dossier | Next transition |\n'
        '| --- | --- |\n'
        '| Agent Harness Surface Map | promote coverage requirement through OpenSpec and '
        'consider a future harness doctor |\n',
    )

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[wide-harness-coverage-principle] is accepted but '
        'docs/studies/README.md:5 preserves stale research phrase '
        "'promote coverage requirement through OpenSpec'"
    ) in issues
    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[agent-harness-doctor] is closed but '
        'docs/studies/README.md:5 preserves stale research phrase '
        "'consider a future harness doctor'"
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_unknown_residue_owner(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    residue = dict(payload['residue_status'][0])
    residue['owner_surface'] = 'unknown-surface'
    payload['residue_status'][0] = residue
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: '
        'residue_status[wide-harness-coverage-principle].owner_surface must reference '
        'a declared surface family'
    ) in issues


def test_collect_agent_harness_surface_map_issues_flags_unrepresented_coverage_finding(
    tmp_path: Path,
) -> None:
    payload = _valid_payload()
    residue = dict(payload['residue_status'][0])
    residue['source_finding_ids'] = []
    payload['residue_status'][0] = residue
    _write_valid_repo(tmp_path, payload)

    issues = module.collect_agent_harness_surface_map_issues(tmp_path)

    assert (
        'docs/_meta/agent_harness_surface_map.json: residue_status does not represent '
        "coverage_findings ids: ['coverage-wide-harness']"
    ) in issues
