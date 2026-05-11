"""Tests for the routing markdown rendering owner."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_facet_coverage
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_facet_issues
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_family_coverage,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_metadata_gaps
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_routing_aids
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import _render_signal_table
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_topology_health,
)
from di_effect_tooling.repo.openspec_change.routing.rendering.markdown import (
    _render_unresolved_routes,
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


def test_render_exception_and_health_sections_emit_stable_fallbacks() -> None:
    metadata_gaps = _render_metadata_gaps([])
    facet_issues = _render_facet_issues([])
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
                'invalid_facet_entries': 0,
            },
        }
    )

    assert metadata_gaps == ['No `change=` metadata gaps were found.']
    assert facet_issues == ['No invalid facet metadata was recorded.']
    assert unresolved == [
        '- `retired-capability` in `retired-change` (archived) is classified as `unknown`.'
    ]
    assert health == [
        '- No-history live capabilities: 1',
        '- Active-only live capabilities: 1',
        '- Resolution issues: unknown=2, invalid-facets=0',
        '- No-history capabilities: `openspec-validation`',
        '- Active-only capabilities: `openspec-validation`',
    ]
