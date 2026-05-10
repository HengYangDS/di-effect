"""Tests for repository pytest reporting helpers."""

# ============================================================================
# Imports
# ============================================================================

import tests._pytest_reporting_helpers

# ============================================================================
# Private Helpers
# ============================================================================


def _state() -> dict:
    return {
        'schema_version': 1,
        'status': None,
        'exit_code': None,
        'run': {},
        'collection': {'selected': 4, 'deselected': 1, 'total': 5},
        'outcomes': tests._pytest_reporting_helpers._empty_outcomes(),  # noqa: SLF001
        'by_layer': {},
        'by_component': {},
        'by_module': {},
        'label_audit': {},
        'warnings': {'count': 0, 'by_category': {}},
        'artifacts': {},
        'slow_tests': [],
        '_node_meta': {},
        '_node_outcomes': {
            'tests/unit/test_demo.py::test_a': {'outcome': 'passed', 'duration_s': 0.1},
            'tests/unit/test_demo.py::test_b': {'outcome': 'passed', 'duration_s': 0.2},
        },
        '_worker_reports': [],
        '_start_ts': None,
        '_written': False,
    }


# ============================================================================
# Tests
# ============================================================================


def test_finalize_report_uses_terminal_stats_for_public_counts() -> None:
    payload = tests._pytest_reporting_helpers._finalize_report(  # noqa: SLF001
        _state(),
        0,
        terminal_stats={
            'passed': [object(), object(), object()],
            'failed': [],
            'skipped': [],
            'xfailed': [],
            'xpassed': [],
            'error': [],
            'deselected': [object(), object()],
        },
    )

    assert payload['collection'] == {'selected': 3, 'deselected': 2, 'total': 5}
    assert payload['outcomes'] == {
        'passed': 3,
        'failed': 0,
        'skipped': 0,
        'xfailed': 0,
        'xpassed': 0,
        'error': 0,
    }


def test_finalize_report_keeps_node_counts_without_terminal_stats() -> None:
    payload = tests._pytest_reporting_helpers._finalize_report(_state(), 0)  # noqa: SLF001

    assert payload['collection'] == {'selected': 4, 'deselected': 1, 'total': 5}
    assert payload['outcomes']['passed'] == 2
