"""Tests for shared runtime publication kernels."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.runtime.publication.runs as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_uses_timestamp_token_when_run_id_is_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'utc_now_token', lambda **_kwargs: '20260419_010203')

    publication = module.RunPublication.resolve(
        tmp_path,
        latest_output='var/artifacts/work_tracking/report/latest.json',
        archive_dir='var/artifacts/work_tracking/report/archive',
        archive_stem='report',
        index_file='var/artifacts/work_tracking/report/index.jsonl',
        default_run_id='daily',
        run_id='',
    )

    assert publication.run_id == '20260419_010203'
    assert publication.archive_path == (
        tmp_path / 'var/artifacts/work_tracking/report/archive/report.20260419_010203.json'
    )


def test_resolve_falls_back_to_default_when_run_id_normalizes_empty(tmp_path: Path) -> None:
    publication = module.RunPublication.resolve(
        tmp_path,
        latest_output='var/artifacts/work_tracking/report/latest.json',
        archive_dir='var/artifacts/work_tracking/report/archive',
        archive_stem='report',
        index_file='var/artifacts/work_tracking/report/index.jsonl',
        default_run_id='daily',
        run_id='***',
    )

    assert publication.run_id == 'daily'


def test_index_entry_adds_shared_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(module, 'utc_now', lambda: '2026-04-19T01:02:03Z')
    publication = module.RunPublication(
        run_id='ops-001',
        latest_path=tmp_path / 'var/artifacts/work_tracking/ops_cycle/latest.json',
        archive_path=tmp_path
        / 'var/artifacts/work_tracking/ops_cycle/archive/ops_cycle.ops-001.json',
        index_path=tmp_path / 'var/artifacts/work_tracking/ops_cycle/index.jsonl',
    )

    entry = publication.index_entry(tmp_path, fields={'status': 'pass', 'exit_code': 0})

    assert entry == {
        'generated_at': '2026-04-19T01:02:03Z',
        'run_id': 'ops-001',
        'status': 'pass',
        'exit_code': 0,
        'latest_path': 'var/artifacts/work_tracking/ops_cycle/latest.json',
        'archive_path': 'var/artifacts/work_tracking/ops_cycle/archive/ops_cycle.ops-001.json',
    }


def test_publish_payload_summary_applies_declarative_spec(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(module, 'utc_now', lambda: '2026-04-19T01:02:03Z')
    publication = module.RunPublication(
        run_id='switch-001',
        latest_path=tmp_path / 'var/artifacts/work_tracking/master_switch/latest.json',
        archive_path=tmp_path / 'var/artifacts/work_tracking/master_switch/archive/switch-001.json',
        index_path=tmp_path / 'var/artifacts/work_tracking/master_switch/index.jsonl',
    )

    entry = publication.publish_payload_summary(
        tmp_path,
        payload={
            'primary_provider': 'gitlab',
            'summary': {
                'step_count': '6',
                'failed_count': '2',
            },
        },
        exit_code=1,
        spec=module.SummaryIndexSpec(
            summary_int_fields=('step_count', 'failed_count'),
            payload_fields=(('primary_provider', 'primary_provider'),),
        ),
        fields={'primary_provider': 'control_plane'},
    )

    assert entry == {
        'generated_at': '2026-04-19T01:02:03Z',
        'run_id': 'switch-001',
        'primary_provider': 'gitlab',
        'status': 'blocked',
        'step_count': 6,
        'failed_count': 2,
        'exit_code': 1,
        'latest_path': 'var/artifacts/work_tracking/master_switch/latest.json',
        'archive_path': 'var/artifacts/work_tracking/master_switch/archive/switch-001.json',
    }
    assert publication.latest_path.is_file()
    assert publication.archive_path.is_file()


def test_publish_payload_summary_writes_summary_derived_index(tmp_path: Path) -> None:
    publication = module.RunPublication(
        run_id='ops-001',
        latest_path=tmp_path / 'var/artifacts/work_tracking/ops_cycle/latest.json',
        archive_path=tmp_path / 'var/artifacts/work_tracking/ops_cycle/archive/ops-001.json',
        index_path=tmp_path / 'var/artifacts/work_tracking/ops_cycle/index.jsonl',
    )

    index_entry = publication.publish_payload_summary(
        tmp_path,
        payload={'summary': {'status': 'pass', 'step_count': 3, 'failed_count': 0}},
        exit_code=0,
        spec=module.SummaryIndexSpec(summary_int_fields=('step_count', 'failed_count')),
    )

    assert index_entry['status'] == 'pass'
    assert index_entry['step_count'] == 3
    assert index_entry['failed_count'] == 0
    assert publication.latest_path.is_file()
    assert publication.archive_path.is_file()
    assert publication.index_path.is_file()
