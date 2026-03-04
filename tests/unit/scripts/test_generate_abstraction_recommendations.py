"""Tests for scripts.maintenance.generate_abstraction_recommendations."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import generate_abstraction_recommendations as recommendations

# ============================================================================
# Tests
# ============================================================================


def test_build_recommendations_filters_and_scores():
    opportunities = [
        {
            'id': 'op-1',
            'action': 'unify-shared-substrate',
            'score': 20,
            'domain': 'backend',
            'files': ['packages/core/a.py', 'packages/core/b.py'],
            'summary': 'merge duplicated logic',
        },
        {
            'id': 'op-2',
            'action': 'rename-symbol',
            'score': 50,
            'files': ['packages/core/c.py'],
        },
    ]
    graph = {
        'metrics': {
            'top_out_degree': [{'path': 'packages/core/a.py', 'degree': 7}],
            'top_in_degree': [],
        }
    }
    rows = recommendations._build_recommendations(  # noqa: SLF001
        opportunities=opportunities,
        graph=graph,
        top=10,
    )
    assert len(rows) == 1
    item = rows[0]
    assert item['opportunity_id'] == 'op-1'
    assert item['action'] == 'unify-shared-substrate'
    assert int(item['recommendation_score']) > int(item['source_score'])


def test_suggest_substrate_for_ir_action():
    target = recommendations._suggest_substrate(  # noqa: SLF001
        files=['packages/core/a.py'],
        action='introduce-ir-substrate',
    )
    assert target.endswith('/ir/core.py')
