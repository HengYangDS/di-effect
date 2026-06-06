"""Focused tests for agent-harness maintenance-question row content."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Callable
from pathlib import Path

import pytest

from di_effect_tooling.repo.policy.checks.surfaces.governance.agent_harness.row_content import (
    collect_maintenance_question_issues,
)
from tests._factories import write_text_fixture

# ============================================================================
# Private Helpers
# ============================================================================


def _payload_with_deferred_question(root: Path) -> dict[str, object]:
    write_text_fixture(root / 'docs' / 'harness-deferred-proof.md', '# Proof\n')
    return {
        'last_updated': '2026-06-05',
        'surface_families': [
            {'id': 'machine-manifests'},
            {'id': 'completion-claims'},
        ],
        'review_triggers': [
            {'id': 'new-harness-surface'},
            {'id': 'harness-improvement-claim'},
        ],
        'maintenance_questions': [
            _maintenance_question('status-report-artifact-posture'),
            _maintenance_question('strong-claim-chronicle-evidence'),
            _deferred_maintenance_question('generated-map-source'),
        ],
    }


def _maintenance_question(row_id: str) -> dict[str, object]:
    return {
        'id': row_id,
        'question': row_id,
        'status': 'unresolved',
        'owner_surface': 'machine-manifests',
        'opened_date': '2026-06-05',
        'review_cadence': 'on-contract-change',
        'decision_surface': 'OpenSpec',
        'rationale': row_id,
    }


def _deferred_maintenance_question(row_id: str) -> dict[str, object]:
    row = _maintenance_question(row_id)
    row.update(
        {
            'status': 'deferred',
            'revisit_trigger': 'Revisit when the machine map gains a second governed source.',
            'review_trigger_refs': ['new-harness-surface', 'harness-improvement-claim'],
            'proof_refs': ['docs/harness-deferred-proof.md'],
        }
    )
    return row


# ============================================================================
# Tests
# ============================================================================


def test_collect_maintenance_question_issues_accepts_deferred_question(
    tmp_path: Path,
) -> None:
    payload = _payload_with_deferred_question(tmp_path)
    issues: list[str] = []

    collect_maintenance_question_issues(
        tmp_path,
        payload,
        issues,
        map_rel_path=Path('docs/_meta/agent_harness_surface_map.json'),
    )

    assert issues == []


@pytest.mark.parametrize(
    ('mutation', 'expected_issue'),
    [
        (
            lambda question: question.pop('revisit_trigger'),
            'maintenance_questions[generated-map-source].revisit_trigger must be non-empty '
            'for deferred maintenance questions',
        ),
        (
            lambda question: question.__setitem__('proof_refs', []),
            'maintenance_questions[generated-map-source].proof_refs must be non-empty '
            'for deferred maintenance questions',
        ),
        (
            lambda question: question.__setitem__('proof_refs', ['docs/missing.md']),
            'maintenance_questions[generated-map-source].proof_refs missing repository artifact: '
            'docs/missing.md',
        ),
        (
            lambda question: question.__setitem__('review_trigger_refs', []),
            'maintenance_questions[generated-map-source].review_trigger_refs must be non-empty '
            'for deferred maintenance questions',
        ),
        (
            lambda question: question.__setitem__('review_trigger_refs', ['missing-trigger']),
            'maintenance_questions[generated-map-source].review_trigger_refs references unknown '
            'review trigger: missing-trigger',
        ),
    ],
)
def test_collect_maintenance_question_issues_flags_invalid_deferred_question(
    tmp_path: Path,
    mutation: Callable[[dict[str, object]], object],
    expected_issue: str,
) -> None:
    payload = _payload_with_deferred_question(tmp_path)
    questions = list(payload['maintenance_questions'])
    question = dict(questions[2])
    mutation(question)
    questions[2] = question
    payload['maintenance_questions'] = questions
    issues: list[str] = []

    collect_maintenance_question_issues(
        tmp_path,
        payload,
        issues,
        map_rel_path=Path('docs/_meta/agent_harness_surface_map.json'),
    )

    assert f'docs/_meta/agent_harness_surface_map.json: {expected_issue}' in issues
