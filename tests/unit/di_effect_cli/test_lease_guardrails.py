"""Tests for control-plane lease takeover guardrails."""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from pathlib import Path

from di_effect_cli.control_plane.commands.lease import guardrails as module
from di_effect_cli.control_plane.io.json import write_json

# ============================================================================
# Private Helpers
# ============================================================================


def _write_lease(path: Path, *, ttl_minutes: int = 1) -> None:
    write_json(
        path,
        {
            'task_id': 'task-demo',
            'agent': 'agent-a',
            'ttl_minutes': ttl_minutes,
            'checkout_root': '/repo-task-demo',
            'task_branch': 'task/task-demo',
            'execution_id': 'exec-1',
        },
        indent=2,
    )


def _age_file(path: Path, *, seconds: int) -> None:
    timestamp = time.time() - seconds
    os.utime(path, (timestamp, timestamp))


# ============================================================================
# Tests
# ============================================================================


def test_lease_takeover_validation_does_not_delete_stale_lease(tmp_path: Path) -> None:
    lease_path = tmp_path / 'task-demo.lock'
    _write_lease(lease_path)
    _age_file(lease_path, seconds=120)

    assert module.lease_takeover_error(lease_path=lease_path, force=True) == ''

    assert lease_path.exists()


def test_lease_takeover_evidence_records_previous_owner_and_ttl(tmp_path: Path) -> None:
    lease_path = tmp_path / 'task-demo.lock'
    _write_lease(lease_path, ttl_minutes=1)
    _age_file(lease_path, seconds=120)

    evidence = module.lease_takeover_evidence(lease_path=lease_path, force=True)

    assert evidence['takeover_kind'] == 'stale-lease-explicit-force'
    assert evidence['previous_task_id'] == 'task-demo'
    assert evidence['previous_agent'] == 'agent-a'
    assert evidence['previous_checkout_root'] == '/repo-task-demo'
    assert evidence['previous_task_branch'] == 'task/task-demo'
    assert evidence['previous_execution_id'] == 'exec-1'
    assert evidence['previous_ttl_minutes'] == 1
    assert evidence['previous_age_seconds'] >= 120


def test_active_lease_takeover_is_rejected_and_has_no_takeover_evidence(tmp_path: Path) -> None:
    lease_path = tmp_path / 'task-demo.lock'
    _write_lease(lease_path, ttl_minutes=120)

    assert module.lease_takeover_error(lease_path=lease_path, force=True) == (
        'Lease is active. Takeover allowed only for stale leases.'
    )
    assert module.lease_takeover_evidence(lease_path=lease_path, force=True) == {}
