"""Tests for ADR/DEC closeout and trace reports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest
from attrs import frozen

import di_effect_tooling.docs.decisions.lifecycle.reporting as module
import di_effect_tooling.docs.decisions.lifecycle.review_reports as review_module
from di_effect_tooling.docs.decisions.lifecycle._json_reports import write_optional_json_report
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphEdge
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphRecord
from tests._docs_check_reporting_assertions import capture_reports
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================


@frozen
class _ArtifactUpdate:
    path: Path


def _record(root: Path, record_id: str, status: str) -> DecisionGraphRecord:
    family = record_id.split('-', 1)[0].lower()
    folder = 'accepted' if status == 'Accepted' else 'archive'
    return DecisionGraphRecord(
        record_id=record_id,
        status=status,
        decision_changed='2026-05-14',
        path=root / 'docs' / family / folder / f'{record_id.lower()}-alpha.md',
        text=f'# {record_id}: Alpha\n',
        supersedes='',
        superseded_by='',
    )


def _record_view(root: Path, record_id: str, *, reviewed: str = '2026-05-14') -> object:
    return review_module._DecisionRecordView(  # noqa: SLF001
        record_id=record_id,
        title=f'{record_id}: Demo',
        status='Accepted',
        decision_version='1.0',
        decision_changed='2026-05-14',
        record_reviewed=reviewed,
        scope='Tooling process' if record_id.startswith('DEC') else 'Architecture boundary',
        path=root / 'docs' / record_id.lower(),
        text='## Decision\n\nConcrete ruling.\n\n## Decision Change Ledger\n',
    )


def _seed_decision_report_schema(
    root: Path,
    report_type: str,
    *,
    schema_version: int = 1,
) -> None:
    schema_name = report_type.replace('_', '-')
    schema_name = schema_name.removesuffix('-report')
    write_json_mapping_file(
        root / 'resources' / 'schema' / 'docos' / f'{schema_name}-report.schema.json',
        {
            'additionalProperties': True,
            'properties': {
                'schema_version': {'const': schema_version},
                'report_type': {'const': report_type},
                'status': {'type': 'string'},
            },
            'required': ['schema_version', 'report_type', 'status'],
            'type': 'object',
        },
        ensure_parent=True,
    )


# ============================================================================
# Tests
# ============================================================================


def test_report_emits_ready_closeout_summary(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    reports = capture_reports(monkeypatch)
    records = [_record(tmp_path, 'ADR-001', 'Accepted'), _record(tmp_path, 'DEC-001', 'Accepted')]
    edges = [
        DecisionGraphEdge(
            'implementation',
            'ADR-001',
            'packages/di-effect-tooling/src/di_effect_tooling/docs/decisions/command.py',
            'binds implementation',
        )
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.decision_artifacts_runtime, 'decision_graph_records', lambda root: records
    )
    monkeypatch.setattr(
        module.decision_graph_runtime, 'decision_graph_edges', lambda root, records: edges
    )
    monkeypatch.setattr(
        module.decision_artifacts_runtime,
        'plan_decision_artifact_updates',
        lambda root: ([], []),
    )

    exit_code = module.run_report(TestNamespace())

    assert exit_code == 0
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'info'
    assert kwargs['report_type'] == 'decision_closeout_report'
    assert 'Decision Record Closeout Report' in report
    assert 'Status                   : ready' in report
    assert 'Primary Records          : 2' in report
    assert 'Generated Artifact Drift : 0' in report
    assert 'no generated decision artifact drift' in report


def test_report_writes_schema_versioned_json(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    capture_reports(monkeypatch)
    records = [_record(tmp_path, 'ADR-001', 'Accepted'), _record(tmp_path, 'DEC-001', 'Accepted')]
    output = 'var/artifacts/docs/decision-report.json'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.decision_artifacts_runtime, 'decision_graph_records', lambda root: records
    )
    monkeypatch.setattr(
        module.decision_graph_runtime, 'decision_graph_edges', lambda root, records: []
    )
    monkeypatch.setattr(
        module.decision_artifacts_runtime,
        'plan_decision_artifact_updates',
        lambda root: ([], []),
    )

    exit_code = module.run_report(TestNamespace(report_json=output))

    assert exit_code == 0
    payload = load_json_mapping_file(tmp_path / output)
    assert payload['schema_version'] == 1
    assert payload['report_type'] == 'decision_closeout_report'
    assert payload['status'] == 'ready'
    assert payload['primary_records'] == 2


def test_decision_review_report_json_rejects_schema_violations(tmp_path: Path) -> None:
    _seed_decision_report_schema(tmp_path, 'decision_spot_check_report', schema_version=2)
    output = 'var/artifacts/docs/spot-check.json'

    with pytest.raises(RuntimeError, match='decision_spot_check_report: schema violation'):
        write_optional_json_report(
            tmp_path,
            output,
            {
                'schema_version': 1,
                'report_type': 'decision_spot_check_report',
                'status': 'ready',
            },
        )

    assert not (tmp_path / output).exists()


def test_report_fails_when_generated_artifacts_drift(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    records = [_record(tmp_path, 'ADR-001', 'Accepted')]
    updates = [_ArtifactUpdate(tmp_path / 'docs' / 'decisions' / 'adr' / 'adr-index.md')]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.decision_artifacts_runtime, 'decision_graph_records', lambda root: records
    )
    monkeypatch.setattr(
        module.decision_graph_runtime, 'decision_graph_edges', lambda root, records: []
    )
    monkeypatch.setattr(
        module.decision_artifacts_runtime,
        'plan_decision_artifact_updates',
        lambda root: (
            updates,
            ['docs/decisions/adr/adr-index.md: generated decision index is out of date'],
        ),
    )

    exit_code = module.run_report(TestNamespace())

    assert exit_code == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert 'Status                   : blocked' in report
    assert 'docs/decisions/adr/adr-index.md: generated decision artifact drift' in report
    assert 'generated decision index is out of date' in report


def test_trace_filters_edges_by_record_package_and_edge_type(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    edges = [
        DecisionGraphEdge(
            'implementation',
            'ADR-001',
            'packages/di-effect-tooling/src/di_effect_tooling/docs/decisions/lifecycle/reporting.py',
            'binds implementation',
        ),
        DecisionGraphEdge('spec', 'DEC-001', 'openspec/specs/document-lifecycle/spec.md', 'links'),
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        module.decision_graph_runtime, 'decision_graph_edges', lambda root, records: edges
    )

    exit_code = module.run_trace(
        TestNamespace(
            record='adr-001',
            package='packages/di-effect-tooling',
            surface='',
            edge_type='implementation',
            target_contains='decisions',
            limit=10,
        )
    )

    assert exit_code == 0
    report, kwargs = reports[0]
    assert kwargs['level'] == 'info'
    assert kwargs['report_type'] == 'decision_trace_report'
    assert 'Matched Edges   : 1' in report
    assert 'ADR-001' in report
    assert 'Tooling automation' in report


def test_trace_filters_command_edges_and_emits_grouping(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    edges = [
        DecisionGraphEdge(
            'command',
            'DEC-001',
            'di-effect docs decision trace',
            'binds command surface',
        ),
        DecisionGraphEdge('implementation', 'ADR-001', 'packages/di-effect-core/src', 'binds'),
    ]

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        module.decision_graph_runtime, 'decision_graph_edges', lambda root, records: edges
    )

    exit_code = module.run_trace(
        TestNamespace(
            command='docs decision',
            group_by='command',
            limit=10,
        )
    )

    assert exit_code == 0
    report, _kwargs = reports[0]
    assert 'Requested Grouping' in report
    assert 'di-effect docs decision trace' in report
    assert 'Command plane' in report
    assert 'Matched Edges   : 1' in report


def test_staleness_reports_old_reviews_and_missing_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _seed_decision_report_schema(tmp_path, 'decision_staleness_report')
    output = 'var/artifacts/docs/decision-staleness.json'
    edges = [
        DecisionGraphEdge('evidence', 'ADR-001', 'docs/missing-proof.md', 'supports ledger'),
        DecisionGraphEdge(
            'spec',
            'DEC-001',
            'openspec/changes/archive/2026-05-14-demo/specs/demo/spec.md',
            'links OpenSpec truth',
        ),
    ]

    monkeypatch.setattr(review_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        review_module,
        'decision_record_views',
        lambda root: [_record_view(root, 'ADR-001', reviewed='2026-01-01')],
    )
    monkeypatch.setattr(
        review_module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        review_module.decision_graph_runtime,
        'decision_graph_edges',
        lambda root, records: edges,
    )

    exit_code = review_module.run_staleness(
        TestNamespace(today='2026-05-14', review_window_days=30, report_json=output)
    )

    assert exit_code == 0
    payload = load_json_mapping_file(tmp_path / output)
    assert payload['schema_version'] == 1
    assert payload['report_type'] == 'decision_staleness_report'
    assert payload['review_window_days'] == 30
    assert payload['stale_records'] == [
        {'record_id': 'ADR-001', 'reason': '133 days since review (2026-01-01)'}
    ]
    assert len(payload['missing_path_references']) == 2
    report, _kwargs = reports[0]
    assert 'Stale Records          : 1' in report
    assert 'Archived OpenSpec Refs : 1' in report
    assert 'Missing Path Refs      : 2' in report
    assert 'ADR-001 : 133 days since review' in report


def test_drift_reports_changed_governed_targets(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _seed_decision_report_schema(tmp_path, 'decision_drift_report')
    output = 'var/artifacts/docs/decision-drift.json'
    edges = [
        DecisionGraphEdge(
            'implementation',
            'ADR-001',
            'packages/di-effect-core/src',
            'binds implementation',
        )
    ]

    monkeypatch.setattr(review_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        review_module,
        'resolve_changed_scope_paths',
        lambda root, base, head, include_untracked: ('packages/di-effect-core/src/demo.py',),
    )
    monkeypatch.setattr(
        review_module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        review_module.decision_graph_runtime,
        'decision_graph_edges',
        lambda root, records: edges,
    )

    exit_code = review_module.run_drift(
        TestNamespace(
            base_ref='origin/dev',
            head_ref='HEAD',
            fail_on_findings=False,
            report_json=output,
        )
    )

    assert exit_code == 0
    payload = load_json_mapping_file(tmp_path / output)
    assert payload['schema_version'] == 1
    assert payload['report_type'] == 'decision_drift_report'
    assert payload['governed_changed_paths'] == ['packages/di-effect-core/src/demo.py']
    assert payload['impacted_records'] == ['ADR-001']
    assert payload['review_candidates'][0]['edge_type'] == 'implementation'
    report, _kwargs = reports[0]
    assert 'Governed Changed Paths : 1' in report
    assert 'Impacted Records       : 1' in report
    assert 'ADR-001 implementation -> packages/di-effect-core/src' in report


def test_drift_reports_command_surface_changes(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    edges = [
        DecisionGraphEdge(
            'command',
            'DEC-001',
            'di-effect docs decision trace',
            'binds command surface',
        )
    ]

    monkeypatch.setattr(review_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        review_module,
        'resolve_changed_scope_paths',
        lambda root, base, head, include_untracked: (
            'packages/di-effect-tooling/src/di_effect_tooling/docs/decisions/command.py',
        ),
    )
    monkeypatch.setattr(
        review_module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        review_module.decision_graph_runtime,
        'decision_graph_edges',
        lambda root, records: edges,
    )

    exit_code = review_module.run_drift(
        TestNamespace(base_ref='origin/dev', head_ref='HEAD', fail_on_findings=False)
    )

    assert exit_code == 0
    report, _kwargs = reports[0]
    assert 'Governed Changed Paths : 1' in report
    assert 'DEC-001 command -> di-effect docs decision trace' in report


def test_spot_check_reports_five_columns(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    _seed_decision_report_schema(tmp_path, 'decision_spot_check_report')
    output = 'var/artifacts/docs/decision-spot-check.json'
    edge = DecisionGraphEdge(
        'evidence',
        'ADR-038',
        'docs/_meta/registry.toml',
        'supports ledger',
    )

    monkeypatch.setattr(review_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        review_module,
        'decision_record_views',
        lambda root: [_record_view(root, 'ADR-038')],
    )
    monkeypatch.setattr(
        review_module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        review_module.decision_graph_runtime,
        'decision_graph_edges',
        lambda root, records: [edge],
    )
    monkeypatch.setattr(
        review_module.decision_boundary_runtime,
        'decision_boundary_findings',
        lambda root: [],
    )

    exit_code = review_module.run_spot_check(TestNamespace(records='ADR-038', report_json=output))

    assert exit_code == 0
    payload = load_json_mapping_file(tmp_path / output)
    assert payload['schema_version'] == 1
    assert payload['report_type'] == 'decision_spot_check_report'
    assert payload['requested_records'] == ['ADR-038']
    assert payload['checked_records'][0]['record_id'] == 'ADR-038'
    report, _kwargs = reports[0]
    assert 'position=ok; meaning=ok; role=ok; mechanism=ok; evidence=ok' in report


def test_default_spot_check_records_are_graph_ranked(tmp_path: Path) -> None:
    records = {
        record_id: _record_view(tmp_path, record_id)
        for record_id in (
            'ADR-001',
            'ADR-002',
            'ADR-003',
            'ADR-004',
            'ADR-005',
            'DEC-001',
            'DEC-002',
            'DEC-003',
            'DEC-004',
        )
    }
    edges = [
        DecisionGraphEdge('evidence', 'ADR-003', 'docs/_meta/registry.toml', 'supports'),
        DecisionGraphEdge('implementation', 'ADR-003', 'packages/di-effect-core', 'binds'),
        DecisionGraphEdge('evidence', 'ADR-001', 'docs/_meta/registry.toml', 'supports'),
        DecisionGraphEdge('evidence', 'ADR-002', 'docs/_meta/registry.toml', 'supports'),
        DecisionGraphEdge('evidence', 'ADR-005', 'docs/_meta/registry.toml', 'supports'),
        DecisionGraphEdge('evidence', 'DEC-002', 'docs/_meta/registry.toml', 'supports'),
        DecisionGraphEdge('command', 'DEC-002', 'di-effect docs decision spot-check', 'binds'),
        DecisionGraphEdge('evidence', 'DEC-001', 'docs/_meta/registry.toml', 'supports'),
        DecisionGraphEdge('evidence', 'DEC-004', 'docs/_meta/registry.toml', 'supports'),
    ]

    selected = review_module._default_spot_check_records(records, edges)  # noqa: SLF001

    assert selected == [
        'ADR-003',
        'ADR-005',
        'ADR-002',
        'ADR-001',
        'DEC-002',
        'DEC-004',
        'DEC-001',
    ]


def test_evidence_bundle_writes_local_bundle(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    output = 'var/evidence/decision.md'
    report_json = 'var/artifacts/docs/decision-evidence.json'

    monkeypatch.setattr(review_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        review_module,
        'decision_record_views',
        lambda root: [_record_view(root, 'DEC-011')],
    )
    monkeypatch.setattr(
        review_module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        review_module.decision_graph_runtime,
        'decision_graph_edges',
        lambda root, records: [],
    )
    monkeypatch.setattr(
        review_module.decision_artifacts_runtime,
        'plan_decision_artifact_updates',
        lambda root: ([], []),
    )

    exit_code = review_module.run_evidence_bundle(
        TestNamespace(
            output=output,
            base_ref='origin/dev',
            head_ref='HEAD',
            report_json=report_json,
        )
    )

    assert exit_code == 0
    text = (tmp_path / output).read_text(encoding='utf-8')
    assert 'Decision Record Closeout Evidence' in text
    assert 'di-effect docs decision trace --group-by command --limit 20' in text
    payload = load_json_mapping_file(tmp_path / report_json)
    assert payload['schema_version'] == 1
    assert payload['report_type'] == 'decision_evidence_bundle_report'
    assert payload['output'] == output
    report, _kwargs = reports[0]
    assert 'Status                   : written' in report


def test_evidence_bundle_rejects_output_outside_var_evidence(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    monkeypatch.setattr(review_module, 'repo_root', lambda: tmp_path)

    exit_code = review_module.run_evidence_bundle(TestNamespace(output='var/artifacts/decision.md'))

    assert exit_code == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert '--output must stay under var/evidence/' in report
    assert not (tmp_path / 'var/artifacts/decision.md').exists()


def test_trace_fails_when_no_edges_match(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    reports = capture_reports(monkeypatch)

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.decision_artifacts_runtime, 'decision_graph_records', lambda root: []
    )
    monkeypatch.setattr(
        module.decision_graph_runtime, 'decision_graph_edges', lambda root, records: []
    )

    exit_code = module.run_trace(
        TestNamespace(
            record='ADR-999', package='', surface='', edge_type='', target_contains='', limit=10
        )
    )

    assert exit_code == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert 'Status          : blocked' in report
    assert 'no matching decision graph edges' in report
