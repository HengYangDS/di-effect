"""Tests for scripts.maintenance.discover_refactor_opportunities."""

# ============================================================================
# Imports
# ============================================================================

import ast
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path

from scripts.maintenance import discover_refactor_opportunities as discover
from tests._json import write_json_document_file
from tests._json import write_jsonl_documents_file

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
    assert isinstance(item.get('signal_rows'), list)
    assert any(str(row.get('type')) == 'module_size' for row in item['signal_rows'])
    principles = item.get('principles')
    assert isinstance(principles, list)
    assert 'SOLID' in principles
    assert float(item['utility_score']) == float(item['score'])
    assert isinstance(item.get('utility'), dict)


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
    write_jsonl_documents_file(path, rows, ensure_ascii=True)
    signal = discover._collect_quality_signal(path, cutoff=now - timedelta(days=1))  # noqa: SLF001
    assert signal is not None
    assert signal['signal'] == 'quality_gate_failures'
    assert int(signal['score']) >= 9


def test_build_report_records_chronicle_input_path(tmp_path: Path):
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'recorded_at_utc': '2099-01-01T00:00:00Z',
                'inscription_refs': ['packages/demo.py'],
            }
        ],
        ensure_ascii=True,
    )

    payload = discover._build_report(  # noqa: SLF001
        root=tmp_path,
        scoring_weights_path=tmp_path / 'var' / 'artifacts' / 'refactor' / 'weights.json',
        chronicle_path=chronicle_path,
        quality_trends_path=tmp_path / 'var' / 'reports' / 'quality' / 'quality-trends.jsonl',
        coverage_xml_path=tmp_path / 'var' / 'reports' / 'tests' / 'coverage.xml',
        cross_platform_report_path=(
            tmp_path / 'var' / 'reports' / 'compliance' / 'cross-platform-compat.json'
        ),
        previous_report_path=tmp_path / 'var' / 'artifacts' / 'refactor' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    assert payload['inputs']['chronicle_path'] == str(chronicle_path)
    assert 'events_path' not in payload['inputs']


def test_collect_churn_signals_reads_chronicle_inscription_refs(tmp_path: Path):
    now = datetime.now(timezone.utc)
    rows = [
        {
            'recorded_at_utc': (now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'inscription_refs': ['packages/demo.py', 'docs/guide.md'],
        },
        {
            'recorded_at_utc': (now - timedelta(minutes=50)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'inscription_refs': ['packages/demo.py'],
        },
        {
            'recorded_at_utc': (now - timedelta(minutes=40)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'inscription_refs': ['packages/demo.py'],
        },
        {
            'recorded_at_utc': (now - timedelta(minutes=30)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'inscription_refs': ['packages/demo.py'],
        },
    ]
    path = tmp_path / 'chronicle.jsonl'
    write_jsonl_documents_file(path, rows, ensure_ascii=True)

    signals = discover._collect_churn_signals(path, cutoff=now - timedelta(days=1))  # noqa: SLF001

    keyed = {str(item['key']): item for item in signals}
    assert 'packages/demo.py' in keyed
    assert keyed['packages/demo.py']['signal'] == 'event_churn'
    assert keyed['packages/demo.py']['details']['hits'] == 4


def test_collect_compaction_signals_reads_chronicle_plan_rows(tmp_path: Path):
    now = datetime.now(timezone.utc)
    rows = [
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'plan',
            'recorded_at_utc': (now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'paths': ['packages/demo.py', 'packages/shared.py'],
            'subject_ids': ['repo.kernel'],
            'transition_ids': ['transition.commit.repo.kernel'],
            'transition_reuse_decisions': ['extract'],
            'compaction_required': True,
        },
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'plan',
            'recorded_at_utc': (now - timedelta(minutes=40)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'paths': ['packages/demo.py'],
            'subject_ids': ['repo.kernel'],
            'transition_ids': ['transition.push.repo.kernel'],
            'transition_reuse_decisions': ['extract'],
            'compaction_required': True,
        },
    ]
    path = tmp_path / 'chronicle.jsonl'
    write_jsonl_documents_file(path, rows, ensure_ascii=True)

    signals = discover._collect_compaction_signals(path, cutoff=now - timedelta(days=1))  # noqa: SLF001

    keyed = {str(item['key']): item for item in signals}
    assert 'packages/demo.py' in keyed
    assert keyed['packages/demo.py']['signal'] == 'chronicle_compaction_required'
    assert keyed['packages/demo.py']['action'] == 'extract-shared-kernel'
    assert keyed['packages/demo.py']['destructive_candidate'] is True
    details = keyed['packages/demo.py']['details']
    assert details['hits'] == 2
    assert details['subject_ids'] == ['repo.kernel']
    assert details['reuse_decisions'] == ['extract']
    assert details['transition_ids'] == [
        'transition.commit.repo.kernel',
        'transition.push.repo.kernel',
    ]
    assert 'packages/shared.py' in keyed
    assert keyed['packages/shared.py']['destructive_candidate'] is False


def test_finalize_opportunities_frontloads_chronicle_compaction_extracts():
    catalog = {}
    discover._merge_signals(  # noqa: SLF001
        catalog,
        [
            {
                'key': 'packages/demo.py',
                'path': 'packages/demo.py',
                'domain': 'core-architecture',
                'signal': 'chronicle_compaction_required',
                'score': 16,
                'destructive_candidate': False,
                'details': {
                    'hits': 1,
                    'subject_ids': ['repo.kernel'],
                    'transition_ids': ['transition.commit.repo.kernel'],
                    'reuse_decisions': ['extract'],
                },
                'action': 'extract-shared-kernel',
            }
        ],
    )

    opportunities = discover._finalize_opportunities(catalog)  # noqa: SLF001

    assert len(opportunities) == 1
    item = opportunities[0]
    assert item['priority'] == 3
    assert item['risk_budget'] == 'medium'
    assert item['recommended_lane'] == 'standard-agentic-workflow'
    assert item['kernel_compaction_frontload'] is True
    assert item['compaction_required'] is True
    assert item['transition_reuse_decisions'] == ['extract']
    assert item['subject_ids'] == ['repo.kernel']
    assert item['transition_ids'] == ['transition.commit.repo.kernel']
    assert 'chronicle compaction residue' in str(item['goal']).lower()
    acceptance = ' '.join(str(row) for row in item['acceptance'])
    assert 'one canonical shared kernel' in acceptance


def test_collect_cross_platform_signals_groups_by_path(tmp_path: Path):
    report = tmp_path / 'cross-platform-compat.json'
    write_json_document_file(
        report,
        {
            'ok': False,
            'issues': [
                'docs/README.md:12 platform-agnostic wording must not rely solely on `just ci`',
                'docs/README.md:27 platform-agnostic wording must not rely solely on `just ci`',
                'scripts/run/run_gitleaks_local.py:1 gitleaks install hints missing required tokens: Windows (PowerShell):',
                'unscoped issue payload',
            ],
        },
        indent=None,
        ensure_ascii=True,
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
    write_json_document_file(report, {'ok': True, 'issues': []}, indent=None, ensure_ascii=True)
    assert discover._collect_cross_platform_signals(report) == []  # noqa: SLF001


def test_function_payloads_handle_missing_end_lineno():
    code = '\n'.join(
        [
            'def sample(value, extra, flag):',
            '    total = value + extra',
            '    if total > 10:',
            '        total = total + len(str(extra))',
            '    if flag and total % 2 == 0:',
            '        return total + value + extra',
            '    return total + value + extra + len(str(flag))',
        ]
    )
    tree = ast.parse(code)
    node = tree.body[0]
    node.end_lineno = None
    lines = code.splitlines()

    body_payload = discover.profile_signals._function_body_payload(node=node, lines=lines)
    semantic_payload = discover.profile_signals._function_semantic_payload(node=node, lines=lines)

    assert body_payload is not None
    assert semantic_payload is not None
    assert int(body_payload['body_lines']) >= 5
    assert int(semantic_payload['line_count']) >= 6


def test_collect_shim_reexport_signals_flags_compat_layer(tmp_path: Path):
    module = tmp_path / 'packages' / 'compat_surface.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(
        '\n'.join(
            [
                '"""Compatibility shim."""',
                'from package.internal import ServiceA',
                'from package.internal import ServiceB',
                '__all__ = ["ServiceA", "ServiceB"]',
                '',
            ]
        ),
        encoding='utf-8',
    )
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_shim_reexport_signals(profiles)
    keyed = {(str(item['path']), str(item['signal'])): item for item in signals}
    assert ('packages/compat_surface.py', 'reexport_shim_surface') in keyed
    assert keyed[('packages/compat_surface.py', 'reexport_shim_surface')]['action'] == (
        'remove-reexport-shims'
    )


def test_collect_shim_reexport_signals_flags_thin_export_surface(tmp_path: Path):
    module = tmp_path / 'packages' / 'thin_surface.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(
        '\n'.join(
            [
                '"""Thin export layer."""',
                'from package.internal import ServiceA',
                'from package.internal import ServiceB',
                '__all__ = ["ServiceA", "ServiceB"]',
                'ALIAS = ServiceA',
                '',
            ]
        ),
        encoding='utf-8',
    )
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_shim_reexport_signals(profiles)
    item = next(
        row
        for row in signals
        if str(row.get('path')) == 'packages/thin_surface.py'
        and str(row.get('signal')) == 'reexport_shim_surface'
    )
    details = item.get('details')
    assert isinstance(details, dict)
    assert details.get('thin_export_surface') is True
    assert details.get('import_only') is False


def test_collect_shim_reexport_signals_ignores_type_checking_outcome_module(tmp_path: Path):
    module = tmp_path / 'packages' / 'result_surface.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(
        '\n'.join(
            [
                'from typing import TYPE_CHECKING',
                'from package.base import Result',
                'from package.types import E, T',
                '__all__ = ["Success", "Failure"]',
                '',
                'if TYPE_CHECKING:',
                '    class Success(Result[E, T]):',
                '        pass',
                '    class Failure(Result[E, T]):',
                '        pass',
                'else:',
                '    class Success(Result[E, T]):',
                '        pass',
                '    class Failure(Result[E, T]):',
                '        pass',
                '',
            ]
        ),
        encoding='utf-8',
    )
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_shim_reexport_signals(profiles)
    assert not any(
        str(item.get('path')) == 'packages/result_surface.py'
        and str(item.get('signal')) == 'reexport_shim_surface'
        for item in signals
    )


def test_collect_shim_reexport_signals_ignores_try_wrapped_cache_module(tmp_path: Path):
    module = tmp_path / 'packages' / 'cache_surface.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(
        '\n'.join(
            [
                'from package.functools import lru_cache',
                '__all__ = ["cache"]',
                '',
                'try:',
                '    from package.functools import cache',
                'except ImportError:',
                '    def cache(fn):',
                '        return lru_cache(maxsize=None)(fn)',
                '',
            ]
        ),
        encoding='utf-8',
    )
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_shim_reexport_signals(profiles)
    assert not any(
        str(item.get('path')) == 'packages/cache_surface.py'
        and str(item.get('signal')) == 'reexport_shim_surface'
        for item in signals
    )


def test_collect_shim_reexport_signals_ignores_value_surface_module(tmp_path: Path):
    module = tmp_path / 'packages' / 'types_surface.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(
        '\n'.join(
            [
                'from typing import TypeVar',
                'from package.keys import DepKey',
                '__all__ = ["R", "K"]',
                '',
                'R = TypeVar("R")',
                'K = TypeVar("K", bound=DepKey)',
                '',
            ]
        ),
        encoding='utf-8',
    )
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_shim_reexport_signals(profiles)
    assert not any(
        str(item.get('path')) == 'packages/types_surface.py'
        and str(item.get('signal')) == 'reexport_shim_surface'
        for item in signals
    )


def test_collect_dry_duplicate_signals_detects_shared_kernel(tmp_path: Path):
    file_a = tmp_path / 'packages' / 'alpha.py'
    file_b = tmp_path / 'scripts' / 'beta.py'
    file_a.parent.mkdir(parents=True, exist_ok=True)
    file_b.parent.mkdir(parents=True, exist_ok=True)
    body = [
        'values = []',
        'for item in payload:',
        '    normalized = str(item).strip().lower()',
        '    normalized = normalized.replace("-", "_").replace(" ", "_")',
        '    normalized = normalized.replace("__", "_")',
        '    if not normalized:',
        '        continue',
        '    if normalized in seen:',
        '        continue',
        '    seen.add(normalized)',
        '    values.append(normalized)',
        'if len(values) > 128:',
        '    return values[:128]',
        'return values',
    ]
    file_a.write_text(
        '\n'.join(
            ['def build_values(payload, seen):', *['    {0}'.format(line) for line in body], '']
        ),
        encoding='utf-8',
    )
    file_b.write_text(
        '\n'.join(
            ['def rebuild_values(payload, seen):', *['    {0}'.format(line) for line in body], '']
        ),
        encoding='utf-8',
    )

    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_dry_duplicate_signals(profiles)
    rows = [item for item in signals if str(item.get('signal')) == 'dry_duplicate_logic']
    assert any(str(item.get('path')) == 'packages/alpha.py' for item in rows)
    assert any(str(item.get('path')) == 'scripts/beta.py' for item in rows)
    assert all(str(item.get('action')) == 'extract-shared-kernel' for item in rows)


def test_collect_python_profiles_includes_examples_and_tests(tmp_path: Path):
    package_file = tmp_path / 'packages' / 'pkg_alpha.py'
    script_file = tmp_path / 'scripts' / 'run_beta.py'
    tool_file = tmp_path / 'tools' / 'tool_gamma.py'
    skill_file = tmp_path / 'skills' / 'skill_delta.py'
    example_file = tmp_path / 'examples' / 'example_eta.py'
    test_file = tmp_path / 'tests' / 'unit' / 'test_theta.py'
    outside_file = tmp_path / 'docs' / 'ignored.py'
    for path in [
        package_file,
        script_file,
        tool_file,
        skill_file,
        example_file,
        test_file,
        outside_file,
    ]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('def run(payload):\n    return payload\n', encoding='utf-8')

    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    by_path = {str(item.get('path') or ''): item for item in profiles}
    assert 'packages/pkg_alpha.py' in by_path
    assert 'scripts/run_beta.py' in by_path
    assert 'tools/tool_gamma.py' in by_path
    assert 'skills/skill_delta.py' in by_path
    assert 'examples/example_eta.py' in by_path
    assert 'tests/unit/test_theta.py' in by_path
    assert 'docs/ignored.py' not in by_path
    assert by_path['examples/example_eta.py']['domain'] == 'feature-delivery'
    assert by_path['tests/unit/test_theta.py']['domain'] == 'quality-gates'


def test_collect_semantic_clone_signals_detects_cross_domain_cluster(tmp_path: Path):
    files = [
        tmp_path / 'packages' / 'alpha.py',
        tmp_path / 'scripts' / 'beta.py',
        tmp_path / 'tools' / 'gamma.py',
        tmp_path / 'skills' / 'delta.py',
    ]
    snippets = [
        [
            'def evaluate_alpha(records):',
            '    score = 0',
            '    for record in records:',
            '        if record > 10:',
            '            score += record * 2',
            '        else:',
            '            score += record - 1',
            '    if score > 120:',
            '        return score // 3',
            '    return score',
            '',
        ],
        [
            'def evaluate_beta(items):',
            '    total = 0',
            '    for item in items:',
            '        if item >= 11:',
            '            total += item * 2',
            '        else:',
            '            total += item - 1',
            '    if total > 125:',
            '        return total // 3',
            '    return total',
            '',
        ],
        [
            'def evaluate_gamma(payload):',
            '    amount = 0',
            '    for value in payload:',
            '        if value > 9:',
            '            amount += value * 2',
            '        else:',
            '            amount += value - 1',
            '    if amount > 140:',
            '        return amount // 3',
            '    return amount',
            '',
        ],
        [
            'def evaluate_delta(batch):',
            '    output = 0',
            '    for entry in batch:',
            '        if entry > 8:',
            '            output += entry * 2',
            '        else:',
            '            output += entry - 1',
            '    if output > 160:',
            '        return output // 3',
            '    return output',
            '',
        ],
    ]
    for path, lines in zip(files, snippets):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('\n'.join(lines), encoding='utf-8')

    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_semantic_clone_signals(profiles)
    rows = [item for item in signals if str(item.get('signal')) == 'semantic_clone_cluster']
    assert any(str(item.get('path')) == 'packages/alpha.py' for item in rows)
    item = next(row for row in rows if str(row.get('path')) == 'packages/alpha.py')
    assert item['action'] == 'unify-shared-substrate'
    assert int(item['details']['max_cluster_size']) >= 3
    assert int(item['details']['max_domain_count']) >= 3


def test_collect_solid_signals_flags_large_responsibility_surface(tmp_path: Path):
    module = tmp_path / 'packages' / 'mega_module.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    chunks = []
    for index in range(24):
        chunks.extend(
            [
                'def handler_{0}(payload):'.format(index),
                '    if payload is None:',
                '        return None',
                '    return payload',
                '',
            ]
        )
    chunks.extend('# filler line {0}'.format(i) for i in range(900))
    module.write_text('\n'.join(chunks) + '\n', encoding='utf-8')

    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_solid_signals(profiles)
    assert len(signals) == 1
    item = signals[0]
    assert item['signal'] == 'solid_srp_breach'
    assert item['action'] == 'split-by-responsibility-destructive'
    assert item['destructive_candidate'] is True


def test_collect_mece_fragmentation_signals_detects_shared_stem(tmp_path: Path):
    roots = [
        tmp_path / 'packages' / 'billing_rules.py',
        tmp_path / 'scripts' / 'billing_rules.py',
        tmp_path / 'tools' / 'billing_rules.py',
        tmp_path / 'skills' / 'billing_rules.py',
    ]
    for path in roots:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('def run():\n    return 1\n', encoding='utf-8')

    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover.profile_signals._collect_mece_fragmentation_signals(profiles)
    assert len(signals) == 1
    item = signals[0]
    assert item['signal'] == 'mece_fragmentation'
    assert item['action'] == 'unify-shared-substrate'
    assert item['details']['stem'] == 'billing_rules'


def test_collect_interface_fragmentation_signals_detects_cross_domain_symbols(tmp_path: Path):
    roots = [
        tmp_path / 'packages' / 'alpha.py',
        tmp_path / 'scripts' / 'beta.py',
        tmp_path / 'tools' / 'gamma.py',
    ]
    for index, path in enumerate(roots):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '\n'.join(
                [
                    'def normalize_payload(payload):',
                    '    return payload',
                    '',
                    'def reconcile_registry(payload):',
                    '    return payload',
                    '',
                    'def helper_{0}(payload):'.format(index),
                    '    return payload',
                    '',
                ]
            ),
            encoding='utf-8',
        )

    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover._collect_interface_fragmentation_signals(profiles)  # noqa: SLF001
    keyed = {str(item.get('path')): item for item in signals}
    assert 'packages/alpha.py' in keyed
    item = keyed['packages/alpha.py']
    assert item['signal'] == 'interface_fragmentation'
    assert item['action'] == 'unify-shared-substrate'
    assert int(item['details']['symbol_count']) >= 2


def test_collect_layer_boundary_signals_flags_cross_layer_import(tmp_path: Path):
    module = tmp_path / 'packages' / 'core.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    module.write_text(
        '\n'.join(
            [
                'import scripts.maintenance.autonomous_evolve',
                'from tests.unit.scripts import test_helper',
                '',
                'def run(payload):',
                '    return payload',
                '',
            ]
        ),
        encoding='utf-8',
    )
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover._collect_layer_boundary_signals(profiles)  # noqa: SLF001
    assert len(signals) == 1
    item = signals[0]
    assert item['signal'] == 'layer_boundary_violation'
    assert item['action'] == 'stabilize-boundary'
    violations = item['details']['violations']
    assert 'packages-imports-scripts' in violations
    assert 'packages-imports-tests' in violations


def test_collect_ir_substrate_signals_detects_cross_domain_ir_hint(tmp_path: Path):
    files = [
        tmp_path / 'packages' / 'trade_schema.py',
        tmp_path / 'scripts' / 'trade_schema.py',
        tmp_path / 'tools' / 'trade_schema.py',
    ]
    for path in files:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('def normalize(payload):\n    return payload\n', encoding='utf-8')
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover._collect_ir_substrate_signals(profiles)  # noqa: SLF001
    assert len(signals) == 1
    item = signals[0]
    assert item['signal'] == 'ir_substrate_candidate'
    assert item['action'] == 'introduce-ir-substrate'
    assert item['details']['file_count'] == 3


def test_collect_rust_offload_signals_flags_hotspot_candidate(tmp_path: Path):
    module = tmp_path / 'packages' / 'hotspot_kernel.py'
    module.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    for index in range(18):
        lines.extend(
            [
                'def stage_{0}(payload):'.format(index),
                '    total = 0',
                '    for item in payload:',
                '        if item % 2 == 0:',
                '            total += item',
                '        else:',
                '            total -= item',
                '    if total > 100:',
                '        return total // 2',
                '    return total',
                '',
            ]
        )
    lines.extend('x = {0}'.format(i) for i in range(300))
    module.write_text('\n'.join(lines) + '\n', encoding='utf-8')
    profiles = discover._collect_python_profiles(tmp_path)  # noqa: SLF001
    signals = discover._collect_rust_offload_signals(profiles)  # noqa: SLF001
    assert len(signals) == 1
    item = signals[0]
    assert item['signal'] == 'rust_offload_candidate'
    assert item['action'] == 'pilot-rust-offload'


def test_select_top_with_principle_coverage_keeps_core_principles():
    rows = [
        {
            'key': 'k-solid',
            'score': 100,
            'principles': ['SOLID'],
        },
        {
            'key': 'k-other',
            'score': 95,
            'principles': ['Reliability'],
        },
        {
            'key': 'k-ssot',
            'score': 20,
            'principles': ['SSOT'],
        },
        {
            'key': 'k-mece',
            'score': 19,
            'principles': ['MECE'],
        },
    ]
    selected = discover._select_top_with_principle_coverage(rows, top=2)  # noqa: SLF001
    keys = {str(item.get('key')) for item in selected}
    assert 'k-solid' in keys
    assert 'k-ssot' in keys or 'k-mece' in keys
    for item in selected:
        assert isinstance(item.get('selected_by'), list)
        assert isinstance(item.get('selection_trace'), dict)


def test_collect_ssot_shadow_signals_flags_duplicate_authority(tmp_path: Path):
    ssot = tmp_path / 'docs' / 'architecture' / 'ARCH_DECISION_LEDGER.md'
    other_a = tmp_path / 'docs' / 'guides' / 'ARCH_DECISION_LEDGER.md'
    other_b = tmp_path / 'docs' / 'research' / 'ARCH_DECISION_LEDGER.md'
    for path in [ssot, other_a, other_b]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('# heading\n', encoding='utf-8')

    signals = discover.ssot_signals.collect_ssot_shadow_signals(tmp_path)
    matched = [
        row
        for row in signals
        if str(row.get('key')) == '__domain__/docs-governance/ssot-shadow/arch_decision_ledger.md'
    ]
    assert len(matched) == 1
    item = matched[0]
    assert item['signal'] == 'ssot_shadow_surface'
    assert item['action'] == 'consolidate-ssot-authority'


def test_collect_ssot_shadow_signals_flags_heading_overlap_without_name_overlap(tmp_path: Path):
    ssot = tmp_path / 'docs' / 'architecture' / 'a.md'
    other = tmp_path / 'docs' / 'research' / 'b.md'
    for path in [ssot, other]:
        path.parent.mkdir(parents=True, exist_ok=True)
    ssot.write_text(
        '\n'.join(['---', 'title: Canonical', '---', '', '# Unified Runtime Contract', '']),
        encoding='utf-8',
    )
    other.write_text('# Unified Runtime Contract\n', encoding='utf-8')

    signals = discover.ssot_signals.collect_ssot_shadow_signals(tmp_path)
    matched = [
        row
        for row in signals
        if str(row.get('key')).startswith('__domain__/docs-governance/ssot-shadow-title/')
    ]
    assert len(matched) == 1
    item = matched[0]
    assert item['signal'] == 'ssot_shadow_surface'
    assert item['action'] == 'consolidate-ssot-authority'
    details = item.get('details')
    assert isinstance(details, dict)
    assert details.get('title') == 'unified runtime contract'


def test_collect_ssot_churn_overlap_signals_from_events(tmp_path: Path):
    now = datetime.now(timezone.utc)
    rows = [
        {
            'ts': (now - timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'payload': {
                'files': [
                    'docs/architecture/framework-overview.md',
                    'docs/studies/overview.md',
                ]
            },
        },
        {
            'ts': (now - timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'payload': {
                'files': [
                    'docs/architecture/framework-overview.md',
                    'docs/studies/overview.md',
                ]
            },
        },
    ]
    path = tmp_path / 'chronicle.jsonl'
    write_jsonl_documents_file(path, rows, ensure_ascii=True)
    signals = discover._collect_ssot_churn_overlap_signals(  # noqa: SLF001
        path,
        cutoff=now - timedelta(days=1),
    )
    assert len(signals) == 1
    item = signals[0]
    assert item['path'] == 'docs/studies/overview.md'
    assert item['signal'] == 'ssot_shadow_surface'
    assert item['action'] == 'consolidate-ssot-authority'
