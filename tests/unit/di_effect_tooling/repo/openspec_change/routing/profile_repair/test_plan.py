"""Tests for OpenSpec profile-repair plan projection."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_change.routing.profile_repair.plan import (
    build_profile_repair_plan,
)
from di_effect_tooling.repo.openspec_change.routing.profile_repair.plan import (
    render_profile_repair_plan_markdown,
)

# ============================================================================
# Tests
# ============================================================================


def test_build_profile_repair_plan_annotates_candidates_and_warning_gates() -> None:
    plan = build_profile_repair_plan(
        {
            'facet_pressure': {
                'profile_repair_candidates': [
                    {
                        'priority': 'high-history',
                        'action': 'review_recommended_facet',
                        'target': 'capability-profile',
                        'capability': 'openspec-validation',
                        'axis': 'surface',
                        'value': 'schema',
                        'entry_count': 12,
                        'active_count': 0,
                        'archived_count': 12,
                        'changes': ['archive-change'],
                        'proposal_paths': [
                            f'openspec/changes/archive/demo-{index}/proposal.md'
                            for index in range(6)
                        ],
                    },
                    {
                        'priority': 'unused-axis',
                        'action': 'review_facet_axis_retention',
                        'target': 'facet-registry',
                        'axis': 'support_status',
                        'entry_count': 0,
                    },
                ]
            }
        },
        max_markdown_candidates=1,
    )

    assert plan['summary'] == {
        'total_candidates': 2,
        'active_pressure_candidates': 0,
        'high_history_candidates': 1,
        'repeated_history_candidates': 0,
        'single_history_candidates': 0,
        'unused_axis_candidates': 1,
        'warning_count': 2,
        'max_markdown_candidates': 1,
    }
    assert plan['warnings'] == [
        {
            'code': 'high_history_profile_pressure',
            'count': 1,
            'message': 'High-history profile pressure candidates should be triaged.',
        },
        {
            'code': 'unused_declared_facet_axes',
            'count': 1,
            'message': 'Declared facet axes with no proposal usage should be reviewed.',
        },
    ]
    assert plan['candidates'][0]['ssot_path'] == (
        'openspec/specs/openspec-validation/capability.toml'
    )
    assert plan['candidates'][1]['ssot_path'] == (
        '.config/tooling/repo/openspec_dynamic_facets.toml'
    )


def test_render_profile_repair_plan_markdown_is_bounded_but_points_to_json() -> None:
    plan = build_profile_repair_plan(
        {
            'facet_pressure': {
                'profile_repair_candidates': [
                    {
                        'priority': 'active',
                        'action': 'review_recommended_facet',
                        'target': 'capability-profile',
                        'capability': f'capability-{index}',
                        'axis': 'surface',
                        'value': 'cli',
                        'entry_count': index + 1,
                        'active_count': 1,
                        'proposal_paths': [
                            f'openspec/changes/demo-{index}-{path_index}/proposal.md'
                            for path_index in range(7)
                        ],
                    }
                    for index in range(2)
                ]
            }
        },
        max_markdown_candidates=1,
    )

    markdown = render_profile_repair_plan_markdown(plan)

    assert '# OpenSpec Profile Repair Plan' in markdown
    assert '`active_profile_pressure`' in markdown
    assert '`openspec/changes/demo-1-4/proposal.md`, ... (+2 more)' in markdown
    assert 'capability-0' not in markdown
    assert 'Showing first 1 profile repair candidates; JSON contains 2 total candidates.' in (
        markdown
    )
