"""Tests for scripts.run.run_agentic_workflow."""

# ============================================================================
# Imports
# ============================================================================

import json
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from pathlib import Path
from types import SimpleNamespace

from scripts.run import run_agentic_workflow

# ============================================================================
# Tests
# ============================================================================


def test_resolve_policy_profile_map():
    assert run_agentic_workflow._resolve_policy_profile('quick') == 'interactive'  # noqa: SLF001
    assert run_agentic_workflow._resolve_policy_profile('standard') == 'supervised'  # noqa: SLF001
    assert run_agentic_workflow._resolve_policy_profile('hardening') == 'unattended'  # noqa: SLF001
    assert run_agentic_workflow._resolve_policy_profile('unknown') == 'supervised'  # noqa: SLF001


def test_write_weekly_metrics_uses_events_and_steps(tmp_path):
    now = datetime.now(timezone.utc)
    week_start = (now - timedelta(days=now.weekday())).replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    add_ts = (week_start + timedelta(hours=1)).strftime('%Y-%m-%dT%H:%M:%SZ')
    done_ts = (week_start + timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M:%SZ')
    root = tmp_path
    agents_dir = root / 'var' / 'tools' / 'agents'
    agents_dir.mkdir(parents=True, exist_ok=True)
    events_path = agents_dir / 'events.log'
    events_path.write_text(
        '\n'.join(
            [
                json.dumps(
                    {
                        'type': 'task.add',
                        'task_id': 'task-1',
                        'ts': add_ts,
                    }
                ),
                json.dumps(
                    {
                        'type': 'task.move',
                        'task_id': 'task-1',
                        'status': 'done',
                        'ts': done_ts,
                    }
                ),
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    evidence = SimpleNamespace(evidence_dir=root / 'var' / 'evidence' / 'wf-1')
    evidence.evidence_dir.mkdir(parents=True, exist_ok=True)
    (evidence.evidence_dir / 'assumptions.json').write_text(
        json.dumps([{'revisit': True}, {'revisit': False}], ensure_ascii=True),
        encoding='utf-8',
    )
    step_results = [
        {'label': 'required-ok', 'required': True, 'exit_code': 0},
        {'label': 'required-fail', 'required': True, 'exit_code': 1},
        {'label': 'optional-fail', 'required': False, 'exit_code': 2},
    ]
    output = run_agentic_workflow._write_weekly_metrics(  # noqa: SLF001
        evidence=evidence,
        root=root,
        env={},
        started_at=add_ts,
        finished_at=done_ts,
        step_results=step_results,
        trace_id='trace-1',
        workflow_id='wf-1',
        policy_profile='supervised',
    )

    assert output == evidence.evidence_dir / 'weekly-metrics.json'
    payload = json.loads(Path(output).read_text(encoding='utf-8'))
    assert payload['trace_id'] == 'trace-1'
    assert payload['workflow_id'] == 'wf-1'
    assert payload['throughput']['tasks_added'] == 1
    assert payload['throughput']['tasks_done'] == 1
    assert payload['lead_time_seconds']['count'] == 1
    assert payload['gates']['required_steps'] == 2
    assert payload['gates']['required_failures'] == 1
    assert payload['feedback']['revisit_assumptions'] == 1
