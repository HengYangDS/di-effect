"""Tests for ``di_effect_tooling.work_tracking.task_description``."""

# ============================================================================
# Imports
# ============================================================================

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
