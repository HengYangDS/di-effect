"""Tests for ADR/DEC closeout and trace reports."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import NamedTuple

import pytest

import di_effect_tooling.docs.decisions.lifecycle.reporting as module
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphEdge
from di_effect_tooling.docs.quality.decisions.decision_automation.graph import DecisionGraphRecord
from tests._docs_reporting_checks_support import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Test Data
# ============================================================================


class _ArtifactUpdate(NamedTuple):
    path: Path


def _record(root: Path, record_id: str, status: str) -> DecisionGraphRecord:
    family = record_id.split('-', 1)[0].lower()
    folder = 'accepted' if status == 'Accepted' else 'archive'
    return DecisionGraphRecord(
        record_id=record_id,
        status=status,
        decision_changed='2026-05-14',
        path=root / 'docs' / family / folder / '{}-alpha.md'.format(record_id.lower()),
        text='# {}: Alpha\n'.format(record_id),
        supersedes='',
        superseded_by='',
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


def test_report_fails_when_generated_artifacts_drift(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    records = [_record(tmp_path, 'ADR-001', 'Accepted')]
    updates = [_ArtifactUpdate(tmp_path / 'docs' / 'adr' / 'adr-index.md')]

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
        lambda root: (updates, ['docs/adr/adr-index.md: generated decision index is out of date']),
    )

    exit_code = module.run_report(TestNamespace())

    assert exit_code == 1
    report, kwargs = reports[0]
    assert kwargs['level'] == 'error'
    assert 'Status                   : blocked' in report
    assert 'docs/adr/adr-index.md: generated decision artifact drift' in report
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
