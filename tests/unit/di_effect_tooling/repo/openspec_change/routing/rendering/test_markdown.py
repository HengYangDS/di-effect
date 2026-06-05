"""Tests for the routing markdown rendering owner."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_facet_coverage
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_facet_issue_inventory,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_facet_issues
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_facet_pressure
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_family_coverage,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_metadata_gaps
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_profile_repair_candidates,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_residual_governance,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_routing_aids
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_signal_table
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_topology_health,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_unresolved_routes,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    render_routing_signal_markdown,
)

# ============================================================================
# Tests
# ============================================================================


def test_render_signal_table_and_routing_aids_include_core_fields() -> None:
    signal = {
        'capability': 'openspec-validation',
        'family': 'spec-governance',
        'owner_object': 'repo-openspec-validation-layer',
        'primary_invariant': 'repo-local validation',
        'active_count': 1,
        'archived_count': 0,
        'total_count': 1,
        'decision_axes': ['surface', 'authority'],
        'routing_question': 'validation?',
        'last_seen_change': 'demo-change',
        'last_seen_state': 'active',
    }

    table = _render_signal_table([signal])
    aids = _render_routing_aids([signal])

    assert table[0] == '## Live Coverage'
    assert '`openspec-validation`' in table[-1]
    assert 'active:demo-change' in table[-1]
    assert aids == [
        '- `openspec-validation`: axes=`surface`, `authority`; invariant=repo-local validation; question=validation?'
    ]


def test_render_routing_signal_markdown_labels_invalid_facet_lifecycle_counts() -> None:
    rendered = render_routing_signal_markdown(
        {
            'summary': {
                'live_capabilities': 1,
                'families_declared': 1,
                'families_used': 1,
                'active_changes_scanned': 0,
                'archived_changes_scanned': 2,
                'proposal_entries_scanned': 3,
                'resolved_entries': 3,
                'invalid_facet_entries': 3,
                'active_invalid_facet_entries': 1,
                'archived_invalid_facet_entries': 2,
            },
            'signals': [],
            'family_coverage': [],
            'history_gaps': {},
            'facet_coverage': {},
            'facet_pressure': {},
            'facet_issues': [],
            'topology_health': {},
            'residual_governance': {},
            'unresolved_routes': [],
        }
    )

    assert '- Invalid facet entries: 3' in rendered
    assert '- Active invalid facet entries: 1' in rendered
    assert '- Archived invalid facet entries: 2' in rendered


def test_render_family_and_facet_coverage_emit_expected_rows() -> None:
    family_lines = _render_family_coverage(
        [
            {
                'family': 'spec-governance',
                'description': 'OpenSpec governance.',
                'live_capabilities': 2,
                'used_capabilities': 1,
                'total_entries': 3,
            }
        ]
    )
    facet_lines = _render_facet_coverage(
        [
            {
                'axis': 'surface',
                'entry_count': 2,
                'used_values': [
                    {
                        'value': 'schema',
                        'count': 2,
                        'capabilities': ['openspec-validation'],
                    }
                ],
            }
        ]
    )

    assert family_lines[-1] == '| `spec-governance` | OpenSpec governance. | 2 | 1 | 3 |'
    assert facet_lines[-1] == '| `surface` | `schema` | 2 | `openspec-validation` |'


def test_render_facet_pressure_emits_profile_drift_rows() -> None:
    pressure_lines = _render_facet_pressure(
        {
            'decision_axis_gaps': [
                {
                    'capability': 'openspec-validation',
                    'axis': 'consumer',
                    'entry_count': 1,
                    'proposal_paths': ['openspec/changes/demo/proposal.md'],
                }
            ],
            'recommendation_gaps': [
                {
                    'capability': 'openspec-validation',
                    'axis': 'surface',
                    'value': 'schema',
                    'entry_count': 2,
                    'proposal_paths': ['openspec/changes/demo/proposal.md'],
                }
            ],
            'unused_declared_axes': [
                {
                    'axis': 'backend_boundary',
                    'allowed_values': ['repo-owned-ir'],
                }
            ],
        }
    )

    assert pressure_lines[0] == ('| Type | Capability | Axis | Value | Entries | Proposal Paths |')
    assert (
        '| `decision-axis` | `openspec-validation` | `consumer` | `n/a` | 1 | '
        '`openspec/changes/demo/proposal.md` |'
    ) in pressure_lines
    assert (
        '| `recommendation` | `openspec-validation` | `surface` | `schema` | 2 | '
        '`openspec/changes/demo/proposal.md` |'
    ) in pressure_lines
    assert '| `unused-axis` | `n/a` | `backend_boundary` | `n/a` | 0 | n/a |' in (pressure_lines)


def test_render_profile_repair_candidates_limits_markdown_rows() -> None:
    rows = [
        {
            'priority': 'active',
            'action': 'review_recommended_facet',
            'target': 'capability-profile',
            'capability': f'capability-{index}',
            'axis': 'surface',
            'value': 'schema',
            'entry_count': index + 1,
            'active_count': 1,
            'proposal_paths': [
                f'openspec/changes/demo-{index}-{path_index}/proposal.md' for path_index in range(7)
            ],
        }
        for index in range(26)
    ]

    rendered = _render_profile_repair_candidates(rows)

    assert rendered[0] == (
        '| Priority | Action | Target | Capability | Axis | Value | Entries | Active | Proposal Paths |'
    )
    assert '`openspec/changes/demo-0-4/proposal.md`, ... (+2 more)' in rendered[2]
    assert 'capability-25' not in '\n'.join(rendered)
    assert rendered[-1] == (
        'Showing first 25 profile repair candidates; JSON contains 26 total candidates.'
    )


def test_render_facet_issue_inventory_labels_lifecycle_semantics() -> None:
    rendered = _render_facet_issue_inventory(
        {
            'active_invalid_facet_entries': 1,
            'archived_invalid_facet_entries': 1,
            'invalid_facet_entries': 2,
        },
        [
            {
                'capability': 'openspec-validation',
                'change_name': 'active-change',
                'state': 'active',
                'issues': ['unknown dynamic facet value `schema-v2` for axis `surface`'],
            },
            {
                'capability': 'taxonomy-governance',
                'change_name': 'archived-change',
                'state': 'archived',
                'issues': ['unknown dynamic facet axis `domain`'],
            },
        ],
    )

    assert rendered == [
        '- Active invalid facet entries: 1',
        '- Archived invalid facet entries: 1',
        '- Total invalid facet entries: 2',
        '- `openspec-validation` in `active-change` (active; active repair pressure) has invalid facet metadata: unknown dynamic facet value `schema-v2` for axis `surface`',
        '- `taxonomy-governance` in `archived-change` (archived; archived diagnostic inventory) has invalid facet metadata: unknown dynamic facet axis `domain`',
    ]


def test_render_exception_and_health_sections_emit_stable_fallbacks() -> None:
    metadata_gaps = _render_metadata_gaps([])
    facet_issues = _render_facet_issues([])
    facet_pressure = _render_facet_pressure({})
    residual = _render_residual_governance(
        {
            'archive_facet_metadata': {
                'archived_invalid_facet_entries': 2,
                'active_invalid_facet_entries': 0,
                'handling': 'preserve-archive-text',
            },
            'live_capability_adoption': {
                'capabilities_without_history': ['evidence-thresholds'],
                'count': 1,
                'handling': 'adoption-signal',
            },
            'profile_repair_state': {
                'profile_repair_candidates': 0,
                'unresolved_routes': 0,
                'handling': 'separate-from-residual-governance',
            },
        }
    )
    unresolved = _render_unresolved_routes(
        [
            {
                'capability': 'retired-capability',
                'change_name': 'retired-change',
                'state': 'archived',
                'category': 'unknown',
            }
        ]
    )
    health = _render_topology_health(
        {
            'live_capabilities_without_history': ['openspec-validation'],
            'active_only_capabilities': [{'capability': 'openspec-validation'}],
            'resolution_issue_counts': {
                'unknown_routes': 2,
                'invalid_facet_entries': 3,
                'active_invalid_facet_entries': 1,
                'archived_invalid_facet_entries': 2,
            },
            'facet_pressure_counts': {
                'decision_axis_gaps': 1,
                'recommendation_gaps': 2,
                'unused_declared_axes': 3,
                'profile_repair_candidates': 0,
            },
        }
    )

    assert metadata_gaps == ['No `change=` metadata gaps were found.']
    assert facet_issues == ['No active or archived invalid facet metadata was recorded.']
    assert facet_pressure == ['No profile facet pressure was recorded.']
    assert residual == [
        '- Archived invalid facet entries: 2 (preserve-archive-text)',
        '- Active invalid facet entries: 0',
        '- No-history live capabilities: 1 (adoption-signal)',
        '- Profile repair candidates: 0 (separate-from-residual-governance)',
        '- Unresolved routes: 0',
        '- Adoption-signal capabilities: `evidence-thresholds`',
    ]
    assert unresolved == [
        '- `retired-capability` in `retired-change` (archived) is classified as `unknown`.'
    ]
    assert health == [
        '- No-history live capabilities: 1',
        '- Active-only live capabilities: 1',
        '- Resolution issues: unknown=2, active-invalid-facets=1, archived-invalid-facets=2, '
        'total-invalid-facets=3',
        '- Facet pressure: decision-axis=1, recommendation=2, unused-axes=3',
        '- Profile repair candidates: 0',
        '- No-history capabilities: `openspec-validation`',
        '- Active-only capabilities: `openspec-validation`',
    ]
