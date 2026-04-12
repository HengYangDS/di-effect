"""Tests for ``di_effect_tooling.work_tracking.task_description``."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.work_tracking.task_description import build_task_description_state_fields
from di_effect_tooling.work_tracking.task_description import parse_task_description

# ============================================================================
# parse_task_description
# ============================================================================


def test_parse_task_description_reads_metadata_section():
    description = '## Metadata\n- status: `in-progress`\n- owner: `alice`\n'

    result = parse_task_description(description)

    assert result['status'] == 'in-progress'
    assert result['owner'] == 'alice'


def test_parse_task_description_reads_legacy_metadata_lines():
    description = '- status: `done`\n- owner: `bob`\n'

    result = parse_task_description(description)

    assert result['status'] == 'done'
    assert result['owner'] == 'bob'


def test_parse_task_description_reads_kernel_compaction_metadata():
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


def test_build_task_description_state_fields_keeps_kernel_compaction_defaults():
    result = build_task_description_state_fields({'owner': 'alice'})

    assert result['responsible_agent_id'] == 'alice'
    assert result['recommended_lane'] == ''
    assert result['kernel_compaction_frontload'] is False
    assert result['compaction_required'] is False
    assert result['transition_reuse_decisions'] == []
    assert result['subject_ids'] == []
    assert result['transition_ids'] == []
