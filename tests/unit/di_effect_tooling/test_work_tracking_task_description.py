"""Tests for work-tracking provider task-description parsing."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.work_tracking.tasks.providers.descriptions import (
    build_task_description_state_fields,
)
from di_effect_tooling.work_tracking.tasks.providers.descriptions import parse_task_description

# ============================================================================
# Tests
# ============================================================================


def test_parse_task_description_reads_metadata_section() -> None:
    description = '## Metadata\n- status: `in-progress`\n- responsible_agent_id: `alice`\n'

    result = parse_task_description(description)

    assert result['status'] == 'in-progress'
    assert result['responsible_agent_id'] == 'alice'


def test_parse_task_description_reads_retired_metadata_lines() -> None:
    description = '- status: `done`\n- responsible_agent_id: `bob`\n'

    result = parse_task_description(description)

    assert result['status'] == 'done'
    assert result['responsible_agent_id'] == 'bob'


def test_parse_task_description_reads_responsible_agent_id_metadata() -> None:
    description = '## Metadata\n- responsible_agent_id: `carol`\n'

    result = parse_task_description(description)

    assert result['responsible_agent_id'] == 'carol'


def test_parse_task_description_ignores_retired_owner_metadata() -> None:
    description = '## Metadata\n- owner: `retired-owner`\n'

    result = parse_task_description(description)

    assert result['responsible_agent_id'] == ''


def test_parse_task_description_reads_kernel_compaction_metadata() -> None:
    description = '\n'.join(
        [
            '## Metadata',
            '- recommended_lane: `kernel`',
            '- kernel_compaction_frontload: `true`',
            '- compaction_required: `true`',
            '- transition_reuse_decisions: `extract, unify`',
            '- subject_ids: `repo.kernel, repo.graph`',
            '- transition_ids: `transition.a, transition.b`',
            '',
        ]
    )

    result = parse_task_description(description)

    assert result['recommended_lane'] == 'kernel'
    assert result['kernel_compaction_frontload'] is True
    assert result['compaction_required'] is True
    assert result['transition_reuse_decisions'] == ['extract', 'unify']
    assert result['subject_ids'] == ['repo.kernel', 'repo.graph']
    assert result['transition_ids'] == ['transition.a', 'transition.b']


def test_parse_task_description_reads_transition_contract_rows() -> None:
    description = '\n'.join(
        [
            '## Transitions',
            '```json',
            '[',
            '  {',
            '    "stage": "commit",',
            '    "reuse_decision": "extract",',
            '    "subject_ids": ["repo.kernel"],',
            '    "compaction_required": true',
            '  }',
            ']',
            '```',
            '',
        ]
    )

    result = parse_task_description(description)

    assert result['transitions'] == [
        {
            'id': 'transition.commit.repo.kernel',
            'stage': 'commit',
            'reuse_decision': 'extract',
            'compaction_required': True,
            'subject_ids': ['repo.kernel'],
        }
    ]


def test_parse_task_description_normalizes_acceptance_rows() -> None:
    description = '\n'.join(
        [
            '## Acceptance',
            '-  Tests pass  ',
            '- Tests pass',
            '- Lint clean',
            '',
        ]
    )

    result = parse_task_description(description)

    assert result['acceptance'] == ['Tests pass', 'Lint clean']


def test_build_task_description_state_fields_keeps_kernel_compaction_defaults() -> None:
    result = build_task_description_state_fields({'responsible_agent_id': 'alice'})

    assert result['responsible_agent_id'] == 'alice'
    assert result['recommended_lane'] == ''
    assert result['kernel_compaction_frontload'] is False
    assert result['compaction_required'] is False
    assert result['transition_reuse_decisions'] == []
    assert result['subject_ids'] == []
    assert result['transition_ids'] == []
    assert result['transitions'] == []


def test_build_task_description_state_fields_prefers_responsible_agent_id() -> None:
    result = build_task_description_state_fields({'responsible_agent_id': 'carol'})

    assert result['responsible_agent_id'] == 'carol'


def test_build_task_description_state_fields_normalizes_acceptance_rows() -> None:
    result = build_task_description_state_fields(
        {'responsible_agent_id': 'alice', 'acceptance': [' Tests pass ', '', 'Tests pass']}
    )

    assert result['acceptance'] == ['Tests pass']
