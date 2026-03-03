"""Tests for scripts.maintenance.discover_refactor_opportunities."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path

from scripts.maintenance import discover_refactor_opportunities as discover

# ============================================================================
# Tests
# ============================================================================


def test_merge_and_finalize_flags_destructive_candidate():
    catalog = {}
    discover._merge_signals(  # noqa: SLF001
        catalog,
        [
            {
                'key': 'packages/demo.py',
                'path': 'packages/demo.py',
                'domain': 'core-architecture',
                'signal': 'module_size',
                'score': 32,
                'destructive_candidate': True,
                'details': {'loc': 920},
                'action': 'split-module-destructive-candidate',
            },
            {
                'key': 'packages/demo.py',
                'path': 'packages/demo.py',
                'domain': 'core-architecture',
                'signal': 'event_churn',
                'score': 12,
                'destructive_candidate': False,
                'details': {'hits': 7},
                'action': 'stabilize-boundary',
            },
        ],
    )
    opportunities = discover._finalize_opportunities(catalog)  # noqa: SLF001
    assert len(opportunities) == 1
    item = opportunities[0]
    assert item['destructive_candidate'] is True
    assert item['risk_budget'] == 'high'
    assert item['priority'] == 4
    assert 'module_size' in item['signals']
    assert 'event_churn' in item['signals']


def test_apply_trends_marks_up_down_flat_and_new():
    rows = [
        {'key': 'k-up', 'score': 20},
        {'key': 'k-down', 'score': 10},
        {'key': 'k-flat', 'score': 7},
        {'key': 'k-new', 'score': 6},
    ]
    previous = {
        'opportunities': [
            {'key': 'k-up', 'score': 15},
            {'key': 'k-down', 'score': 15},
            {'key': 'k-flat', 'score': 7},
        ]
    }
    discover._apply_trends(rows, previous)  # noqa: SLF001
    trends = {str(item['key']): str(item['trend']) for item in rows}
    assert trends['k-up'] == 'up'
    assert trends['k-down'] == 'down'
    assert trends['k-flat'] == 'flat'
    assert trends['k-new'] == 'new'


def test_collect_quality_signal_from_recent_failures(tmp_path: Path):
    now = datetime.now(timezone.utc)
    rows = [
        {
            'timestamp': (now - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'checks': {
                'ruff_check': {'ok': False},
                'doc_checks_fast': {'ok': True},
            },
        },
        {
            'timestamp': (now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'checks': {
                'ruff_check': {'ok': False},
            },
        },
    ]
    path = tmp_path / 'quality-trends.jsonl'
    path.write_text(
        '\n'.join(json.dumps(row, ensure_ascii=True) for row in rows) + '\n', encoding='utf-8'
    )
    signal = discover._collect_quality_signal(path, cutoff=now - timedelta(days=1))  # noqa: SLF001
    assert signal is not None
    assert signal['signal'] == 'quality_gate_failures'
    assert int(signal['score']) >= 9


def test_collect_cross_platform_signals_groups_by_path(tmp_path: Path):
    report = tmp_path / 'cross-platform-compat.json'
    report.write_text(
        json.dumps(
            {
                'ok': False,
                'issues': [
                    'docs/README.md:12 platform-agnostic wording must not rely solely on `make ci`',
                    'docs/README.md:27 platform-agnostic wording must not rely solely on `make ci`',
                    'scripts/run/run_gitleaks_local.py:1 gitleaks install hints missing required tokens: Windows (PowerShell):',
                    'unscoped issue payload',
                ],
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )

    signals = discover._collect_cross_platform_signals(report)  # noqa: SLF001
    keyed = {str(item['key']): item for item in signals}
    assert 'docs/README.md' in keyed
    assert 'scripts/run/run_gitleaks_local.py' in keyed
    assert '__domain__/quality-gates/cross-platform' in keyed
    assert keyed['docs/README.md']['signal'] == 'cross_platform_regression'
    assert keyed['docs/README.md']['action'] == 'cross-platform-hardening'


def test_collect_cross_platform_signals_returns_empty_for_ok_report(tmp_path: Path):
    report = tmp_path / 'cross-platform-compat.json'
    report.write_text(
        json.dumps({'ok': True, 'issues': []}, ensure_ascii=True) + '\n', encoding='utf-8'
    )
    assert discover._collect_cross_platform_signals(report) == []  # noqa: SLF001
