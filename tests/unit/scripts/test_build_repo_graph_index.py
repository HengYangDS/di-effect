"""Tests for scripts.maintenance.build_repo_graph_index."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import build_repo_graph_index as graph_index

# ============================================================================
# Tests
# ============================================================================


def test_build_edges_resolves_local_imports():
    profiles = [
        {'path': 'packages/a.py', 'imports': ['pkg.b', 'external.lib']},
        {'path': 'packages/b.py', 'imports': []},
    ]
    module_index = {
        'pkg.a': 'packages/a.py',
        'pkg.b': 'packages/b.py',
    }
    edges = graph_index._build_edges(  # noqa: SLF001
        profiles=profiles,
        module_index=module_index,
    )
    assert len(edges) == 1
    edge = edges[0]
    assert edge['source'] == 'packages/a.py'
    assert edge['target'] == 'packages/b.py'
    assert edge['symbol'] == 'pkg.b'


def test_defaults_include_tests_for_full_framework_scope():
    assert graph_index._DEFAULTS.include_tests is True  # noqa: SLF001


def test_build_metrics_uses_graph_kernel_projection():
    metrics = graph_index._build_metrics(  # noqa: SLF001
        nodes=[
            {'id': 'packages/a.py'},
            {'id': 'packages/b.py'},
            {'id': 'packages/c.py'},
        ],
        edges=[
<<<<<<< HEAD
            {'source': 'packages/a.py', 'target': 'packages/b.py', 'type': 'import', 'symbol': 'pkg.b'},
            {'source': 'packages/a.py', 'target': 'packages/c.py', 'type': 'import', 'symbol': 'pkg.c'},
            {'source': 'packages/b.py', 'target': 'packages/c.py', 'type': 'import', 'symbol': 'pkg.c'},
||||||| cdf0a5b61
=======
            {
                'source': 'packages/a.py',
                'target': 'packages/b.py',
                'type': 'import',
                'symbol': 'pkg.b',
            },
            {
                'source': 'packages/a.py',
                'target': 'packages/c.py',
                'type': 'import',
                'symbol': 'pkg.c',
            },
            {
                'source': 'packages/b.py',
                'target': 'packages/c.py',
                'type': 'import',
                'symbol': 'pkg.c',
            },
>>>>>>> dev
        ],
    )

    assert metrics['node_count'] == 3
    assert metrics['edge_count'] == 3
    assert metrics['top_out_degree'][0] == {'path': 'packages/a.py', 'degree': 2}
    assert metrics['top_in_degree'][0] == {'path': 'packages/c.py', 'degree': 2}
