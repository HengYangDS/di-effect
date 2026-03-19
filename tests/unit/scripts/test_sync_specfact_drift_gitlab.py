"""Tests for scripts.maintenance.sync_specfact_drift_gitlab."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.maintenance import sync_specfact_drift_gitlab as module

# ============================================================================
# Tests
# ============================================================================


def test_normalize_finding_maps_owner_and_sla_defaults():
    finding = module._normalize_finding(  # noqa: SLF001
        row={
            'id': 'DRIFT-1',
            'title': 'Dependency drift detected',
            'severity': 'high',
            'owner': 'Platform Team',
            'description': 'Runtime and spec dependency ranges diverged.',
            'path': 'docs/ssot/planning/00/02_ARCHIVE/07_ENTERPRISE_AGENTIC_MASTER_EXECUTION_PLAN.md',
            'line': 76,
            'labels': ['governance', 'specfact'],
        },
        default_owner='architecture-committee',
        default_sla_days=9,
    )
    assert finding is not None
    assert finding['severity'] == 'high'
    assert finding['owner'] == 'platform-team'
    assert finding['sla_days'] == 3
    assert finding['line'] == 76
    assert 'governance' in finding['labels']


def test_plan_actions_marks_unchanged_and_close_when_resolved():
    finding = module._normalize_finding(  # noqa: SLF001
        row={'id': 'DRIFT-2', 'title': 'Spec mismatch', 'severity': 'medium'},
        default_owner='architecture-committee',
        default_sla_days=7,
    )
    assert finding is not None
    payload = module._build_issue_payload(finding=finding, sync_label='specfact-drift')  # noqa: SLF001
    existing = [
        {
            'iid': 12,
            'title': payload['title'],
            'description': payload['description'],
            'labels': payload['labels'],
            'due_date': payload['due_date'],
        },
        {
            'iid': 13,
            'title': 'old drift issue',
            'description': '<!-- di-effect-specfact-drift-key:deadbeefdeadbeef -->\n',
            'labels': ['specfact-drift'],
            'due_date': '',
        },
    ]
    plan = module._plan_actions(  # noqa: SLF001
        findings=[finding],
        existing_issues=existing,
        sync_label='specfact-drift',
        close_resolved=True,
    )
    operations = [str(item['operation']) for item in plan]
    assert 'unchanged' in operations
    assert 'close' in operations


def test_plan_actions_marks_update_when_labels_drift():
    finding = module._normalize_finding(  # noqa: SLF001
        row={'id': 'DRIFT-3', 'title': 'Runtime drift', 'severity': 'critical'},
        default_owner='architecture-committee',
        default_sla_days=7,
    )
    assert finding is not None
    payload = module._build_issue_payload(finding=finding, sync_label='specfact-drift')  # noqa: SLF001
    existing = [
        {
            'iid': 22,
            'title': payload['title'],
            'description': payload['description'],
            'labels': ['specfact-drift'],
            'due_date': payload['due_date'],
        }
    ]
    plan = module._plan_actions(  # noqa: SLF001
        findings=[finding],
        existing_issues=existing,
        sync_label='specfact-drift',
        close_resolved=False,
    )
    assert len(plan) == 1
    assert plan[0]['operation'] == 'update'


def test_run_missing_report_is_warning_when_specfact_optional(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        drift_report='var/artifacts/specfact/drift_report.json',
        report_json='var/artifacts/specfact/drift_issue_sync.json',
        sync_label='specfact-drift',
        default_owner='architecture-committee',
        default_sla_days=7,
        max_findings=20,
        max_issue_pages=2,
        close_resolved=False,
        apply=False,
        resolve_existing=False,
        require_specfact=False,
        timeout_seconds=5,
        gitlab_url=None,
        gitlab_token=None,
        gitlab_project_id=None,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 0
    payload = json.loads((tmp_path / args.report_json).read_text(encoding='utf-8'))
    assert payload['metrics']['warnings'] == 1
    assert payload['metrics']['errors'] == 0


def test_run_missing_report_fails_when_specfact_required(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        drift_report='var/artifacts/specfact/drift_report.json',
        report_json='var/artifacts/specfact/drift_issue_sync.json',
        sync_label='specfact-drift',
        default_owner='architecture-committee',
        default_sla_days=7,
        max_findings=20,
        max_issue_pages=2,
        close_resolved=False,
        apply=False,
        resolve_existing=False,
        require_specfact=True,
        timeout_seconds=5,
        gitlab_url=None,
        gitlab_token=None,
        gitlab_project_id=None,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1
    payload = json.loads((tmp_path / args.report_json).read_text(encoding='utf-8'))
    assert payload['metrics']['errors'] == 1
