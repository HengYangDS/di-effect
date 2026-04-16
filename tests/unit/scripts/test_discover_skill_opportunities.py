"""Tests for scripts.maintenance.discover_skill_opportunities."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import discover_skill_opportunities
from scripts.maintenance import skill_opportunity_runtime as opportunity_runtime
from tests._json import write_json_document_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_classify_path_maps_known_domains():
    assert opportunity_runtime._classify_path('docs/architecture/README.md') == 'docs-governance'  # noqa: SLF001
    assert opportunity_runtime._classify_path('tools/mcp/config.json') == 'mcp-profile'  # noqa: SLF001
    assert opportunity_runtime._classify_path('.config/tooling/mcp/catalog.toml') == 'mcp-profile'  # noqa: SLF001
    assert opportunity_runtime._classify_path('./.config/tooling/mcp/catalog.toml') == 'mcp-profile'  # noqa: SLF001
    assert (
        opportunity_runtime._classify_path('.config/tooling/agents/team/README.md')
        == 'coordination'
    )  # noqa: SLF001
    assert opportunity_runtime._classify_path('scripts/run/run_tests.py') == 'quality-gates'  # noqa: SLF001
    assert opportunity_runtime._classify_path('skills/demo/SKILL.md') == 'skills-platform'  # noqa: SLF001


def test_build_report_emits_create_and_update_with_trends(tmp_path):
    root = tmp_path
    skills_root = root / 'skills'
    quality_skill = skills_root / 'di-effect-quality-gate-triage'
    quality_skill.mkdir(parents=True, exist_ok=True)
    (quality_skill / 'SKILL.md').write_text(
        '\n'.join(
            [
                '---',
                'name: di-effect-quality-gate-triage',
                'description: quality checks',
                '---',
                '',
                '# Quality',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    chronicle_path = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'task.add',
                'ts': '2099-01-01T00:00:00Z',
                'files': ['skills/new-skill/SKILL.md', 'scripts/run/run_tests.py'],
            }
        ],
    )

    assumptions_path = root / 'var' / 'evidence' / 'run-1' / 'assumptions.json'
    assumptions_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        assumptions_path,
        [
            {
                'context': 'mcp profile mismatch',
                'decision': 'retry',
                'reason': 'needs profile guardrail',
                'revisit': True,
            }
        ],
        indent=None,
        ensure_ascii=True,
    )

    tests_summary = root / 'var' / 'reports' / 'tests' / 'summary.json'
    tests_summary.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        tests_summary,
        {'status': 'failed', 'exit_code': 1, 'outcomes': {'failed': 1}},
        indent=None,
        ensure_ascii=True,
    )

    coverage_xml = root / 'var' / 'reports' / 'tests' / 'coverage.xml'
    coverage_xml.write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines><line number="1" hits="0"/></lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )

    previous_path = root / 'var' / 'artifacts' / 'skills' / 'opportunities.json'
    previous_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        previous_path,
        {
            'opportunities': [
                {'id': 'create:di-effect-skill-evolution-ops:skills-platform', 'score': 1},
            ]
        },
        indent=None,
        ensure_ascii=True,
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=skills_root,
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=chronicle_path,
        tests_summary_path=tests_summary,
        coverage_xml_path=coverage_xml,
        previous_report_path=previous_path,
        window_days=36500,
        top=10,
        target_coverage=0.95,
    )

    opportunities = payload['opportunities']
    assert isinstance(opportunities, list)
    ids = [item['id'] for item in opportunities]
    assert 'update:di-effect-quality-gate-triage:quality-gates' in ids
    assert 'create:di-effect-skill-evolution-ops:skills-platform' in ids
    skill_item = next(
        item
        for item in opportunities
        if item['id'] == 'create:di-effect-skill-evolution-ops:skills-platform'
    )
    assert skill_item['trend'] == 'up'
    assert int(skill_item['delta']) >= 0
    diagnostics = payload['diagnostics']
    assert diagnostics['status'] == 'opportunities_found'
    assert diagnostics['selected_domain_count'] == len(opportunities)
    assert diagnostics['filtered_domain_count'] == 0
    assert diagnostics['input_health']['chronicle']['status'] == 'recent'
    assert diagnostics['input_health']['assumptions_root']['status'] == 'recent'
    assert diagnostics['input_health']['tests_summary']['status'] == 'recent'
    assert diagnostics['input_health']['coverage_xml']['status'] == 'recent'


def test_build_report_emits_no_recent_signal_diagnostics_when_empty(tmp_path, monkeypatch):
    root = tmp_path
    monkeypatch.setattr(
        discover_skill_opportunities,
        'resolve_discovery_inputs',
        lambda **kwargs: {
            'assumptions_root': {
                'configured_path': kwargs['evidence_root'],
                'path': kwargs['evidence_root'],
                'source': 'configured',
                'fallback_used': False,
            },
            'chronicle': {
                'configured_path': kwargs['chronicle_path'],
                'path': kwargs['chronicle_path'],
                'source': 'configured',
                'fallback_used': False,
            },
            'tests_summary': {
                'configured_path': kwargs['tests_summary_path'],
                'path': kwargs['tests_summary_path'],
                'source': 'configured',
                'fallback_used': False,
            },
            'coverage_xml': {
                'configured_path': kwargs['coverage_xml_path'],
                'path': kwargs['coverage_xml_path'],
                'source': 'configured',
                'fallback_used': False,
            },
        },
    )
    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=root / 'var' / 'system' / 'chronicle.jsonl',
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=14,
        top=5,
        target_coverage=0.95,
    )

    assert payload['opportunities'] == []
    diagnostics = payload['diagnostics']
    assert diagnostics['status'] == 'no_recent_signals'
    assert diagnostics['selected_domain_count'] == 0
    assert diagnostics['filtered_domain_count'] == 0
    assert diagnostics['input_counts']['chronicle_rows_in_window'] == 0
    assert diagnostics['input_health']['chronicle']['status'] == 'missing'
    assert diagnostics['input_health']['assumptions_root']['status'] == 'missing'
    assert diagnostics['input_health']['tests_summary']['status'] == 'missing'
    assert diagnostics['input_health']['coverage_xml']['status'] == 'missing'
    assert 'Some discovery inputs are missing, empty, or stale' in diagnostics['message']
    markdown = discover_skill_opportunities.opportunity_runtime._render_markdown(payload)
    assert '## Diagnostics' in markdown
    assert 'Input health' in markdown
    assert 'no_recent_signals' in markdown


def test_build_report_resolves_autonomy_events_when_control_plane_log_missing(
    tmp_path,
    monkeypatch,
):
    root = tmp_path
    autonomy_events = root / 'var' / 'artifacts' / 'autonomy' / 'events.jsonl'
    autonomy_events.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        autonomy_events,
        [
            {
                'finished_at': '2099-01-01T00:00:00Z',
                'final_changed_files': ['scripts/run/run_tests.py', 'tests/unit/test_demo.py'],
            }
        ],
    )
    monkeypatch.setattr(
        discover_skill_opportunities,
        'resolve_discovery_inputs',
        lambda **kwargs: {
            'assumptions_root': {
                'configured_path': kwargs['evidence_root'],
                'path': kwargs['evidence_root'],
                'source': 'configured',
                'fallback_used': False,
            },
            'chronicle': {
                'configured_path': kwargs['chronicle_path'],
                'path': autonomy_events,
                'source': 'autonomy_cycle',
                'fallback_used': True,
            },
            'tests_summary': {
                'configured_path': kwargs['tests_summary_path'],
                'path': kwargs['tests_summary_path'],
                'source': 'configured',
                'fallback_used': False,
            },
            'coverage_xml': {
                'configured_path': kwargs['coverage_xml_path'],
                'path': kwargs['coverage_xml_path'],
                'source': 'configured',
                'fallback_used': False,
            },
        },
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=root / 'var' / 'system' / 'chronicle.jsonl',
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    diagnostics = payload['diagnostics']
    assert diagnostics['input_health']['chronicle']['status'] == 'recent'
    assert diagnostics['input_health']['chronicle']['resolution_source'] == 'autonomy_cycle'
    assert diagnostics['input_health']['chronicle']['fallback_used'] is True
    assert diagnostics['input_counts']['chronicle_rows_in_window'] == 1
    ids = [item['id'] for item in payload['opportunities']]
    assert 'create:di-effect-quality-gate-triage:quality-gates' in ids


def test_build_report_prefers_chronicle_when_available(tmp_path):
    root = tmp_path
    chronicle_path = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'recorded_at_utc': '2099-01-01T00:00:00Z',
                'paths': ['scripts/run/run_tests.py', 'tests/unit/test_demo.py'],
            }
        ],
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=root / 'var' / 'system' / 'chronicle.jsonl',
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    diagnostics = payload['diagnostics']
    assert diagnostics['input_health']['chronicle']['status'] == 'recent'
    assert diagnostics['input_health']['chronicle']['resolution_source'] == 'configured'
    assert diagnostics['input_health']['chronicle']['fallback_used'] is False
    ids = [item['id'] for item in payload['opportunities']]
    assert 'create:di-effect-quality-gate-triage:quality-gates' in ids


def test_build_report_resolves_test_artifacts_from_fallback_report_dir(tmp_path):
    root = tmp_path
    fallback_root = root / 'var' / 'tmp' / 'reports' / 'tests'
    fallback_root.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        fallback_root / 'summary.json',
        {
            'status': 'failed',
            'exit_code': 1,
            'outcomes': {'failed': 1, 'error': 0},
        },
        indent=None,
        ensure_ascii=True,
    )
    (fallback_root / 'coverage.xml').write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines><line number="1" hits="0"/></lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=root / 'var' / 'system' / 'chronicle.jsonl',
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    diagnostics = payload['diagnostics']
    assert diagnostics['input_health']['tests_summary']['status'] == 'recent'
    assert diagnostics['input_health']['tests_summary']['resolution_source'].startswith(
        'fallback_report_root'
    )
    assert diagnostics['input_health']['coverage_xml']['status'] == 'recent'
    assert diagnostics['input_health']['coverage_xml']['resolution_source'] == 'tests_summary_peer'
    assert payload['quality']['status'] == 'failed'
    assert payload['quality']['coverage_ratio'] == 0.8
    assert payload['inputs']['resolved_inputs']['tests_summary']['resolved_path'] == str(
        fallback_root / 'summary.json'
    )


def test_build_report_resolves_evidence_and_reports_from_primary_worktree(tmp_path, monkeypatch):
    root = tmp_path / 'task'
    root.mkdir(parents=True, exist_ok=True)
    (root / '.git').write_text('gitdir: mock\n', encoding='utf-8')
    primary_root = tmp_path / 'primary'
    primary_root.mkdir(parents=True, exist_ok=True)

    chronicle_path = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'task.add',
                'ts': '2099-01-01T00:00:00Z',
                'files': ['scripts/run/run_tests.py'],
            }
        ],
    )

    assumptions_path = primary_root / 'var' / 'evidence' / 'run-1' / 'assumptions.json'
    assumptions_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        assumptions_path,
        [
            {
                'id': '2099-01-01T00:00:00Z-auto-1',
                'timestamp': '2099-01-01T00:00:00Z',
                'context': 'primary evidence fallback',
            }
        ],
        indent=None,
        ensure_ascii=True,
    )

    reports_root = primary_root / 'var' / 'reports' / 'tests'
    reports_root.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        reports_root / 'summary.json',
        {'status': 'failed', 'exit_code': 1, 'outcomes': {'failed': 1}},
        indent=None,
        ensure_ascii=True,
    )
    (reports_root / 'coverage.xml').write_text(
        '\n'.join(
            [
                '<coverage line-rate="0.80">',
                '  <packages>',
                '    <package name="pkg">',
                '      <classes>',
                '        <class filename="packages/a.py">',
                '          <lines><line number="1" hits="0"/></lines>',
                '        </class>',
                '      </classes>',
                '    </package>',
                '  </packages>',
                '</coverage>',
            ]
        ),
        encoding='utf-8',
    )
    sync_report = root / 'var' / 'artifacts' / 'skills' / 'opportunity_tasks.json'
    sync_report.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        sync_report,
        {
            'generated_at': '2099-01-01T00:00:00Z',
            'actions': [],
        },
        indent=None,
        ensure_ascii=True,
    )

    monkeypatch.setattr(
        discover_skill_opportunities,
        'resolve_discovery_inputs',
        lambda **kwargs: {
            'assumptions_root': {
                'configured_path': kwargs['evidence_root'],
                'path': primary_root / 'var' / 'evidence',
                'source': 'primary_worktree_evidence',
                'fallback_used': True,
            },
            'chronicle': {
                'configured_path': kwargs['chronicle_path'],
                'path': chronicle_path,
                'source': 'configured',
                'fallback_used': False,
            },
            'tests_summary': {
                'configured_path': kwargs['tests_summary_path'],
                'path': primary_root / 'var' / 'reports' / 'tests' / 'summary.json',
                'source': 'primary_report_root_configured_name',
                'fallback_used': True,
            },
            'coverage_xml': {
                'configured_path': kwargs['coverage_xml_path'],
                'path': primary_root / 'var' / 'reports' / 'tests' / 'coverage.xml',
                'source': 'tests_summary_peer',
                'fallback_used': True,
            },
        },
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=chronicle_path,
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    diagnostics = payload['diagnostics']
    assert diagnostics['input_health']['chronicle']['status'] == 'recent'
    assert diagnostics['input_health']['assumptions_root']['status'] == 'recent'
    assert diagnostics['input_health']['assumptions_root']['resolution_source'] == (
        'primary_worktree_evidence'
    )
    assert diagnostics['input_health']['tests_summary']['status'] == 'recent'
    assert diagnostics['input_health']['tests_summary']['resolution_source'].startswith(
        'primary_report_root'
    )
    assert diagnostics['input_health']['coverage_xml']['status'] == 'recent'
    assert diagnostics['input_health']['coverage_xml']['resolution_source'] == 'tests_summary_peer'
    assert diagnostics['input_health_summary']['inputs_status'] == 'healthy'
    assert payload['quality']['status'] == 'failed'
    assert payload['quality']['coverage_ratio'] == 0.8


def test_build_report_emits_filtered_diagnostics_for_pending_dynamic_domain(tmp_path):
    root = tmp_path
    chronicle_path = root / 'var' / 'system' / 'chronicle.jsonl'
    chronicle_path.parent.mkdir(parents=True, exist_ok=True)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'task.add',
                'ts': '2099-01-01T00:00:00Z',
                'files': ['pipelines/risk_engine/build.py'],
            }
        ],
    )

    payload = discover_skill_opportunities._build_report(  # noqa: SLF001
        root=root,
        skills_root=root / 'skills',
        evidence_root=root / 'var' / 'evidence',
        chronicle_path=chronicle_path,
        tests_summary_path=root / 'var' / 'reports' / 'tests' / 'summary.json',
        coverage_xml_path=root / 'var' / 'reports' / 'tests' / 'coverage.xml',
        previous_report_path=root / 'var' / 'artifacts' / 'skills' / 'opportunities.json',
        window_days=36500,
        top=5,
        target_coverage=0.95,
    )

    assert payload['opportunities'] == []
    diagnostics = payload['diagnostics']
    assert diagnostics['status'] == 'signals_filtered'
    assert diagnostics['primary_skip_reason'] == 'insufficient_dynamic_hits'
    assert diagnostics['filtered_domain_count'] == 1
    top_filtered = diagnostics['top_filtered_domains']
    assert top_filtered[0]['domain'] == 'risk-engine'
    assert top_filtered[0]['reason'] == 'insufficient_dynamic_hits'
    markdown = discover_skill_opportunities.opportunity_runtime._render_markdown(payload)
    assert 'insufficient_dynamic_hits' in markdown


def test_rank_opportunities_applies_learned_scoring_and_domain_multiplier():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    bucket = domain_signals['docs-governance']
    bucket['task_hits'] = 2
    bucket['revisit_hits'] = 1
    bucket['gate_failures'] = 0
    bucket['coverage_gap'] = 0.10
    scoring = {
        'task_hit_weight': 4,
        'revisit_weight': 8,
        'gate_failure_weight': 10,
        'coverage_gap_weight': 100,
        'create_bonus': 6,
        'domain_multipliers': {'docs-governance': 1.2},
    }
    opportunities = discover_skill_opportunities._rank_opportunities(  # noqa: SLF001
        domain_signals=domain_signals,
        existing_skills={},
        scoring=scoring,
        outcome_stats={'overall': {'completion_rate': 0.7, 'reopen_rate': 0.1}, 'domains': {}},
        top=5,
    )
    assert len(opportunities) == 1
    item = opportunities[0]
    # base = (2*4 + 1*8 + round(0.1*100)=10) + create_bonus 6 = 32, then *1.2 => 38
    assert item['score'] == 38
    assert float(item['score_multiplier']) == 1.2
    assert float(item['utility_score']) == 38.4
    assert item['selection_trace']['selected_by'] == ['priority_score_rank']


def test_apply_event_signals_uses_text_and_blocked_state_without_files():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    rows = [
        {
            'type': 'kernel.chronicle',
            'recorded_at_utc': '2099-01-01T00:00:00Z',
            'payload': {
                'type': 'task.move',
                'status': 'blocked',
                'title': 'MCP profile render blocked',
                'goal': 'fix mcp profile mismatch',
            },
        }
    ]
    discover_skill_opportunities._apply_event_signals(  # noqa: SLF001
        domain_signals,
        rows,
        opportunity_runtime._parse_ts('2090-01-01T00:00:00Z'),  # noqa: SLF001
    )
    bucket = domain_signals['mcp-profile']
    assert int(bucket['task_hits']) == 1
    assert int(bucket['text_hits']) == 1
    assert int(bucket['blocked_hits']) == 1


def test_apply_event_signals_tracks_cross_domain_conflicts():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    rows = [
        {
            'type': 'task.add',
            'ts': '2099-01-01T00:00:00Z',
            'files': ['docs/guides/README.md'],
            'title': 'MCP profile mismatch',
        }
    ]
    discover_skill_opportunities._apply_event_signals(  # noqa: SLF001
        domain_signals,
        rows,
        opportunity_runtime._parse_ts('2090-01-01T00:00:00Z'),  # noqa: SLF001
    )
    docs_bucket = domain_signals['docs-governance']
    mcp_bucket = domain_signals['mcp-profile']
    assert int(docs_bucket['conflict_hits']) >= 1
    assert int(mcp_bucket['conflict_hits']) >= 1


def test_rank_opportunities_includes_dynamic_domain_with_enough_hits():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    rows = [
        {
            'type': 'task.add',
            'ts': '2099-01-01T00:00:00Z',
            'files': ['pipelines/risk_engine/build.py'],
        },
        {
            'type': 'task.add',
            'ts': '2099-01-02T00:00:00Z',
            'files': ['pipelines/risk_engine/runner.py'],
        },
    ]
    discover_skill_opportunities._apply_event_signals(  # noqa: SLF001
        domain_signals,
        rows,
        opportunity_runtime._parse_ts('2090-01-01T00:00:00Z'),  # noqa: SLF001
    )
    opportunities = discover_skill_opportunities._rank_opportunities(  # noqa: SLF001
        domain_signals=domain_signals,
        existing_skills={},
        scoring=discover_skill_opportunities.opportunity_runtime.DEFAULT_SCORING_WEIGHTS,  # noqa: SLF001
        outcome_stats={'overall': {'completion_rate': 0.7, 'reopen_rate': 0.1}, 'domains': {}},
        top=10,
    )
    ids = [str(item.get('id') or '') for item in opportunities]
    assert 'create:di-effect-risk-engine:risk-engine' in ids


def test_rank_opportunities_adds_confidence_roi_and_priority_score():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    bucket = domain_signals['quality-gates']
    bucket['task_hits'] = 3
    bucket['text_hits'] = 1
    bucket['blocked_hits'] = 1
    bucket['revisit_hits'] = 2
    bucket['gate_failures'] = 1
    bucket['coverage_gap'] = 0.05
    bucket['samples'] = ['a', 'b', 'c']
    outcome_stats = {
        'overall': {'completion_rate': 0.7, 'reopen_rate': 0.1},
        'domains': {'quality-gates': {'completion_rate': 0.8, 'reopen_rate': 0.1}},
    }
    opportunities = discover_skill_opportunities._rank_opportunities(  # noqa: SLF001
        domain_signals=domain_signals,
        existing_skills={},
        scoring=discover_skill_opportunities.opportunity_runtime.DEFAULT_SCORING_WEIGHTS,  # noqa: SLF001
        outcome_stats=outcome_stats,
        top=5,
    )
    assert len(opportunities) == 1
    item = opportunities[0]
    assert float(item['confidence']) > 0.0
    assert float(item['expected_roi']) > 0.0
    assert int(item['priority_score']) > 0
    assert float(item['utility_score']) > 0.0
    assert isinstance(item.get('utility'), dict)
    assert item['selection_trace']['details']['rank'] == 1
    assert 'conflict_hits' in item['signals']


def test_rank_opportunities_applies_novelty_decay_for_persistent_flat_items():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    bucket = domain_signals['docs-governance']
    bucket['task_hits'] = 2
    bucket['text_hits'] = 1
    bucket['blocked_hits'] = 0
    bucket['revisit_hits'] = 1
    bucket['gate_failures'] = 0
    bucket['coverage_gap'] = 0.0
    bucket['samples'] = ['a']
    previous_payload = {
        'opportunities': [
            {
                'id': 'create:di-effect-ssot-doc-governance:docs-governance',
                'stability_runs': 4,
                'trend': 'flat',
            }
        ]
    }
    opportunities = discover_skill_opportunities._rank_opportunities(  # noqa: SLF001
        domain_signals=domain_signals,
        existing_skills={},
        scoring=discover_skill_opportunities.opportunity_runtime.DEFAULT_SCORING_WEIGHTS,  # noqa: SLF001
        outcome_stats={'overall': {'completion_rate': 0.7, 'reopen_rate': 0.1}, 'domains': {}},
        top=5,
        previous_payload=previous_payload,
    )
    assert len(opportunities) == 1
    item = opportunities[0]
    assert float(item['novelty_decay']) < 1.0
    assert float(item['novelty']) < 0.8


def test_load_sync_feedback_weights_builds_adaptive_domain_multipliers(tmp_path):
    root = tmp_path
    latest = root / 'var' / 'artifacts' / 'skills' / 'opportunity_tasks.json'
    latest.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        latest,
        {
            'generated_at': '2099-01-02T00:00:00Z',
            'actions': [
                {'domain': 'docs-governance', 'status': 'created'},
                {'domain': 'docs-governance', 'status': 'reopened'},
                {'domain': 'quality-gates', 'status': 'failed'},
            ],
            'planning': {
                'skipped': [
                    {'domain': 'quality-gates', 'reason': 'below_confidence'},
                    {'domain': 'quality-gates', 'reason': 'below_roi'},
                    {'domain': 'docs-governance', 'reason': 'below_roi'},
                    {'domain': 'docs-governance', 'reason': 'already_open'},
                ]
            },
        },
        indent=None,
        ensure_ascii=True,
    )
    feedback = opportunity_runtime._load_sync_feedback_weights(  # noqa: SLF001
        root=root,
        window_days=36500,
        latest_report_path=latest,
        history_glob='var/artifacts/skills/history/opportunity_tasks_*.json',
    )
    weights = feedback['weights']
    assert float(weights['docs-governance']) >= 1.0
    assert float(weights['quality-gates']) <= 1.0
    diagnostics = feedback['diagnostics']
    assert diagnostics['docs-governance']['samples'] == 3
    assert diagnostics['docs-governance']['converged_skips'] == 1


def test_apply_stability_marks_create_as_ready_after_persistence():
    opportunities = [
        {
            'id': 'create:di-effect-risk-engine:risk-engine',
            'action': 'create',
            'domain': 'risk-engine',
            'confidence': 0.60,
            'signals': {'dynamic_hits': 2},
        }
    ]
    discover_skill_opportunities._apply_stability(  # noqa: SLF001
        opportunities,
        previous_payload={},
    )
    assert opportunities[0]['stability_runs'] == 1
    assert opportunities[0]['promotion_ready'] is False

    second = [
        {
            'id': 'create:di-effect-risk-engine:risk-engine',
            'action': 'create',
            'domain': 'risk-engine',
            'confidence': 0.60,
            'signals': {'dynamic_hits': 2},
        }
    ]
    discover_skill_opportunities._apply_stability(  # noqa: SLF001
        second,
        previous_payload={'opportunities': opportunities},
    )
    assert second[0]['stability_runs'] == 2
    assert second[0]['promotion_ready'] is True


def test_load_sync_pressure_signals_collects_domain_pressure(tmp_path):
    report = tmp_path / 'var' / 'artifacts' / 'skills' / 'opportunity_tasks.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        report,
        {
            'generated_at': '2099-01-01T00:00:00Z',
            'actions': [
                {'domain': 'quality-gates', 'status': 'failed'},
                {'domain': 'quality-gates', 'status': 'created'},
            ],
            'planning': {
                'skipped': [
                    {'domain': 'quality-gates', 'reason': 'not_promotion_ready'},
                    {'domain': 'quality-gates', 'reason': 'below_confidence'},
                ]
            },
        },
        indent=None,
        ensure_ascii=True,
    )
    payload = discover_skill_opportunities._load_sync_pressure_signals(  # noqa: SLF001
        root=tmp_path,
        window_days=36500,
        latest_report_path=report,
        history_glob='var/artifacts/skills/history/opportunity_tasks_*.json',
    )
    domain_stats = payload['domain_stats']
    assert domain_stats['quality-gates']['failed_hits'] == 1
    assert domain_stats['quality-gates']['pressure_hits'] == 1
    assert domain_stats['quality-gates']['noise_hits'] == 1


def test_load_causality_signals_collects_diverged_and_shift(tmp_path):
    causality = tmp_path / 'var' / 'evidence' / 'run-a' / 'skill-opportunity-causality.json'
    causality.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        causality,
        {
            'generated_at': '2099-01-01T00:00:00Z',
            'inferred_links': [
                {'domain': 'quality-gates', 'relation': 'diverged'},
                {'domain': 'quality-gates', 'relation': 'aligned'},
            ],
            'ranking_deltas': [
                {'domain': 'quality-gates', 'state': 'new'},
                {'domain': 'quality-gates', 'state': 'stable'},
            ],
        },
        indent=None,
        ensure_ascii=True,
    )
    payload = discover_skill_opportunities._load_causality_signals(  # noqa: SLF001
        evidence_root=tmp_path / 'var' / 'evidence',
        window_days=36500,
        history_glob='*/skill-opportunity-causality.json',
    )
    domain_stats = payload['domain_stats']
    assert domain_stats['quality-gates']['diverged_hits'] == 1
    assert domain_stats['quality-gates']['aligned_hits'] == 1
    assert domain_stats['quality-gates']['shift_hits'] == 1


def test_rank_opportunities_includes_sync_and_causality_signals():
    domain_signals = discover_skill_opportunities._init_domain_signals()  # noqa: SLF001
    bucket = domain_signals['quality-gates']
    bucket['sync_pressure_hits'] = 2
    bucket['sync_failed_hits'] = 1
    bucket['sync_noise_hits'] = 1
    bucket['causality_diverged_hits'] = 1
    bucket['causality_aligned_hits'] = 1
    bucket['causality_shift_hits'] = 1
    bucket['samples'] = ['sync pressure', 'causality diverged']
    opportunities = discover_skill_opportunities._rank_opportunities(  # noqa: SLF001
        domain_signals=domain_signals,
        existing_skills={},
        scoring=discover_skill_opportunities.opportunity_runtime.DEFAULT_SCORING_WEIGHTS,  # noqa: SLF001
        outcome_stats={'overall': {'completion_rate': 0.7, 'reopen_rate': 0.1}, 'domains': {}},
        top=5,
    )
    assert len(opportunities) == 1
    item = opportunities[0]
    signals = item['signals']
    assert int(signals['sync_pressure_hits']) == 2
    assert int(signals['sync_failed_hits']) == 1
    assert int(signals['causality_diverged_hits']) == 1
    assert int(signals['causality_shift_hits']) == 1
    assert int(item['score']) > 0
    assert float(item['utility_score']) > 0.0
    assert item['selection_trace']['selected_by'] == ['priority_score_rank']
