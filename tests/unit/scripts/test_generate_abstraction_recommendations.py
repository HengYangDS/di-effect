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


def test_build_recommendations_frontloads_kernel_compaction_extracts():
    opportunities = [
        {
            'id': 'kernel-op',
            'action': 'extract-shared-kernel',
            'score': 16,
            'domain': 'core-architecture',
            'files': ['packages/core/demo.py', 'packages/core/shared.py'],
            'signals': ['chronicle_compaction_required'],
            'details': {
                'chronicle_compaction_required': {
                    'subject_ids': ['repo.kernel'],
                    'transition_ids': ['transition.commit.repo.kernel'],
                    'reuse_decisions': ['extract'],
                }
            },
            'summary': 'clear chronicle compaction residue',
        },
        {
            'id': 'plain-op',
            'action': 'extract-shared-kernel',
            'score': 18,
            'domain': 'core-architecture',
            'files': ['packages/core/other.py'],
            'summary': 'plain extraction',
        },
    ]
    graph = {'metrics': {'top_out_degree': [], 'top_in_degree': []}}

    rows = recommendations._build_recommendations(  # noqa: SLF001
        opportunities=opportunities,
        graph=graph,
        top=10,
    )

    assert [str(item['opportunity_id']) for item in rows] == ['kernel-op', 'plain-op']
    item = rows[0]
    assert item['kernel_compaction_frontload'] is True
    assert item['compaction_required'] is True
    assert item['transition_reuse_decisions'] == ['extract']
    assert item['subject_ids'] == ['repo.kernel']
    assert item['transition_ids'] == ['transition.commit.repo.kernel']
<<<<<<< HEAD
    assert any('chronicle compaction residue' in str(step).lower() for step in item['execution_plan'])
||||||| cdf0a5b61
=======
    assert any(
        'chronicle compaction residue' in str(step).lower() for step in item['execution_plan']
    )
>>>>>>> dev
    assert int(item['recommendation_score']) > int(item['source_score'])


def test_build_recommendations_uses_materialized_kernel_metadata_snapshot():
    rows = recommendations._build_recommendations(  # noqa: SLF001
        opportunities=[
            {
                'id': 'kernel-op',
                'action': 'extract-shared-kernel',
                'score': 16,
                'domain': 'core-architecture',
                'files': ['packages/core/demo.py'],
                'recommended_lane': 'standard-agentic-workflow',
                'kernel_compaction_frontload': True,
                'compaction_required': True,
                'transition_reuse_decisions': ['extract'],
                'subject_ids': ['repo.kernel'],
                'transition_ids': ['transition.commit.repo.kernel'],
                'summary': 'materialized kernel metadata',
            }
        ],
        graph={'metrics': {'top_out_degree': [], 'top_in_degree': []}},
        top=10,
    )

    assert len(rows) == 1
    assert rows[0]['kernel_compaction_frontload'] is True
    assert rows[0]['compaction_required'] is True
    assert rows[0]['transition_reuse_decisions'] == ['extract']
    assert rows[0]['subject_ids'] == ['repo.kernel']
    assert rows[0]['transition_ids'] == ['transition.commit.repo.kernel']


def test_suggest_substrate_for_ir_action():
    target = recommendations._suggest_substrate(  # noqa: SLF001
        files=['packages/core/a.py'],
        action='introduce-ir-substrate',
    )
    assert target.endswith('/ir/core.py')


def test_build_recommendations_prefers_graph_projection_over_cached_metrics():
    opportunities = [
        {
            'id': 'op-graph',
            'action': 'unify-shared-substrate',
            'score': 20,
            'domain': 'backend',
            'files': ['packages/core/a.py'],
            'summary': 'graph-driven scoring',
        }
    ]
    graph = {
        'nodes': [
            {'id': 'packages/core/a.py'},
            {'id': 'packages/core/b.py'},
            {'id': 'packages/core/c.py'},
        ],
        'edges': [
            {'source': 'packages/core/a.py', 'target': 'packages/core/b.py', 'type': 'import'},
            {'source': 'packages/core/a.py', 'target': 'packages/core/c.py', 'type': 'import'},
        ],
        'metrics': {
            'top_out_degree': [{'path': 'packages/core/a.py', 'degree': 0}],
            'top_in_degree': [],
        },
    }

    rows = recommendations._build_recommendations(  # noqa: SLF001
        opportunities=opportunities,
        graph=graph,
        top=10,
    )

    assert len(rows) == 1
    assert int(rows[0]['recommendation_score']) == 22
