"""Tests for di_effect_tooling.repo.heartbeat_runtime."""

# ============================================================================
# Imports
# ============================================================================

import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone

from di_effect_tooling.repo import heartbeat_runtime as module
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_heartbeat_age_seconds_prefers_payload_timestamp(tmp_path):
    now = datetime(2026, 4, 8, 12, 0, tzinfo=timezone.utc)
    target = tmp_path / 'heartbeat.json'
    target.write_text(
        '{"updated_at": "2026-04-08T11:55:00Z"}\n',
        encoding='utf-8',
    )

    assert module.heartbeat_age_seconds(target, now=now) == 300.0


def test_heartbeat_age_seconds_falls_back_to_mtime_on_invalid_payload(tmp_path):
    now = datetime(2026, 4, 8, 12, 0, tzinfo=timezone.utc)
    target = tmp_path / 'heartbeat.json'
    write_json_text_file(target, '{invalid json}\n')
    modified_at = now - timedelta(seconds=45)
    target.touch()
    timestamp = modified_at.timestamp()
    os.utime(target, (timestamp, timestamp))

    assert module.heartbeat_age_seconds(target, now=now) == 45.0


def test_temporal_worker_heartbeat_is_fresh_requires_allowed_state(tmp_path):
    now = datetime(2026, 4, 8, 12, 0, tzinfo=timezone.utc)
    target = tmp_path / 'temporal_worker_heartbeat.json'
    target.write_text(
        '\n'.join(
            (
                '{',
                '  "state": "paused",',
                '  "generated_at": "2026-04-08T11:59:58Z"',
                '}',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    assert module.temporal_worker_heartbeat_is_fresh(target, max_age_seconds=30, now=now) is False


def test_temporal_worker_heartbeat_is_fresh_uses_generated_at_and_min_age_floor(tmp_path):
    now = datetime(2026, 4, 8, 12, 0, tzinfo=timezone.utc)
    target = tmp_path / 'temporal_worker_heartbeat.json'
    target.write_text(
        '\n'.join(
            (
                '{',
                '  "state": "running",',
                '  "generated_at": "2026-04-08T11:59:54Z"',
                '}',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    assert module.temporal_worker_heartbeat_is_fresh(target, max_age_seconds=5, now=now) is True


def test_temporal_worker_heartbeat_is_fresh_falls_back_to_mtime_when_generated_at_invalid(tmp_path):
    now = datetime(2026, 4, 8, 12, 0, tzinfo=timezone.utc)
    target = tmp_path / 'temporal_worker_heartbeat.json'
    target.write_text(
        '\n'.join(
            (
                '{',
                '  "state": "starting",',
                '  "generated_at": "not-a-timestamp"',
                '}',
            )
        )
        + '\n',
        encoding='utf-8',
    )
    modified_at = now - timedelta(seconds=8)
    target.touch()
    timestamp = modified_at.timestamp()
    os.utime(target, (timestamp, timestamp))

    assert module.temporal_worker_heartbeat_is_fresh(target, max_age_seconds=5, now=now) is True
