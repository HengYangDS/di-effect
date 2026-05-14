"""Tests for dry-run-first decision transaction runtime."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.decisions.lifecycle.transactions.update as module
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_transaction_defaults_to_dry_run(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []

    def _run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module.decision_update_runtime, 'run', _run)

    exit_code = module.run(
        TestNamespace(
            record_id='ADR-001',
            from_version='1.0',
            version='1.1',
            bump='minor',
            change_date='2026-05-14',
            review_date='2026-05-14',
            change_class='Clarified',
            authority_delta='Clarify decision text.',
            impact='Narrows interpretation without expanding decision authority.',
            evidence='[Decision](#decision)',
            refresh_derived=False,
        )
    )

    assert exit_code == 0
    assert len(captured) == 1
    assert captured[0].record_id == 'ADR-001'
    assert captured[0].dry_run is True
    assert captured[0].report_title == 'Decision transaction'


def test_transaction_apply_enables_write_path(monkeypatch: pytest.MonkeyPatch) -> None:
    captured = []

    def _run(args: object) -> int:
        captured.append(args)
        return 0

    monkeypatch.setattr(module.decision_update_runtime, 'run', _run)

    exit_code = module.run(TestNamespace(record_id='DEC-001', apply=True))

    assert exit_code == 0
    assert captured[0].dry_run is False
