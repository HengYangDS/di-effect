"""Tests for scripts.maintenance.assess_temporal_migration."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import assess_temporal_migration as module
from tests._json import load_json_mapping_file
from tests._json import write_json_mapping_file
from tests._json import write_jsonl_documents_file

# ============================================================================
# Tests
# ============================================================================


def test_run_recommends_temporal_when_doctor_ready_and_signals_met(
    monkeypatch, tmp_path: Path
) -> None:
    doctor_path = tmp_path / 'runtime-doctor.json'
    write_json_mapping_file(
        doctor_path,
        {
            'exit_code': 0,
            'issues': [],
            'docker_status': {
                'all_required_running': True,
                'all_required_healthy': True,
            },
        },
        indent=None,
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        report_path='temporal-assessment.json',
        doctor_report_path='runtime-doctor.json',
        require_multi_worker=True,
        require_workflow_replay=True,
        require_distributed_compensation=False,
        require_cross_service_durability=False,
        minimum_positive_signals=2,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 0
    report = load_json_mapping_file(tmp_path / 'temporal-assessment.json')
    assert report['recommendation'] == 'temporal_ready'
    assert report['migrate_now'] is True


def test_run_requires_hardening_when_signals_not_met(monkeypatch, tmp_path: Path) -> None:
    doctor_path = tmp_path / 'runtime-doctor.json'
    write_json_mapping_file(
        doctor_path,
        {
            'exit_code': 0,
            'issues': [],
            'docker_status': {
                'all_required_running': True,
                'all_required_healthy': True,
            },
        },
        indent=None,
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        report_path='temporal-assessment.json',
        doctor_report_path='runtime-doctor.json',
        require_multi_worker=True,
        require_workflow_replay=False,
        require_distributed_compensation=False,
        require_cross_service_durability=False,
        minimum_positive_signals=2,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 0
    report = load_json_mapping_file(tmp_path / 'temporal-assessment.json')
    assert report['recommendation'] == 'temporal_hardening_required'
    assert report['migrate_now'] is False
    assert 'insufficient_temporal_signals' in report['reasons']


def test_run_returns_nonzero_when_doctor_report_not_ready(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        report_path='temporal-assessment.json',
        doctor_report_path='missing-doctor.json',
        require_multi_worker=True,
        require_workflow_replay=True,
        require_distributed_compensation=True,
        require_cross_service_durability=True,
        minimum_positive_signals=2,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 2
    report = load_json_mapping_file(tmp_path / 'temporal-assessment.json')
    assert report['recommendation'] == 'temporal_hardening_required'
    assert report['doctor_state']['reason'] == 'doctor_report_missing'


def test_run_auto_signals_can_recommend_temporal(monkeypatch, tmp_path: Path) -> None:
    doctor_path = tmp_path / 'runtime-doctor.json'
    write_json_mapping_file(
        doctor_path,
        {
            'exit_code': 0,
            'issues': [],
            'docker_status': {
                'all_required_running': True,
                'all_required_healthy': True,
            },
        },
        indent=None,
    )
    runs_path = tmp_path / 'scheduler_runs.jsonl'
    write_jsonl_documents_file(
        runs_path,
        [
            {
                'name': 'single_agent_cycle',
                'started_at': '2026-03-06T00:00:00Z',
                'finished_at': '2026-03-06T00:20:00Z',
                'exit_code': 1,
            },
            {
                'name': 'learning_ingest',
                'started_at': '2026-03-06T00:30:00Z',
                'finished_at': '2026-03-06T00:42:00Z',
                'exit_code': 1,
            },
            {
                'name': 'learning_tune',
                'started_at': '2026-03-06T01:00:00Z',
                'finished_at': '2026-03-06T01:12:00Z',
                'exit_code': 1,
            },
        ],
    )
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    args = SimpleNamespace(
        report_path='temporal-assessment.json',
        doctor_report_path='runtime-doctor.json',
        scheduler_runs_path='scheduler_runs.jsonl',
        require_multi_worker=False,
        require_workflow_replay=False,
        require_distributed_compensation=False,
        require_cross_service_durability=False,
        auto_signals=True,
        max_scheduler_samples=200,
        minimum_events_for_auto_signal=1,
        failure_rate_threshold=0.10,
        p95_duration_seconds_threshold=300.0,
        minimum_failure_events_for_compensation=2,
        minimum_distinct_failing_jobs=2,
        minimum_positive_signals=2,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 0
    report = load_json_mapping_file(tmp_path / 'temporal-assessment.json')
    assert report['recommendation'] == 'temporal_ready'
    assert report['auto_signals']['require_multi_worker'] is True
    assert report['auto_signals']['require_workflow_replay'] is True


def test_detect_auto_signals_requires_minimum_events() -> None:
    auto = module._detect_auto_signals(  # noqa: SLF001
        metrics={
            'available': True,
            'considered_records': 1,
            'failure_rate': 1.0,
            'p95_duration_seconds': 999.0,
            'failure_count': 1,
            'distinct_failing_jobs': 1,
            'distinct_job_count': 1,
        },
        minimum_events=5,
        failure_rate_threshold=0.2,
        p95_duration_threshold=120.0,
        minimum_failure_events_for_compensation=1,
        minimum_distinct_failing_jobs=1,
    )
    assert auto == {
        'require_multi_worker': False,
        'require_workflow_replay': False,
        'require_distributed_compensation': False,
        'require_cross_service_durability': False,
    }
