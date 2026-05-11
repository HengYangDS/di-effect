"""Tests for doctor plan snapshot helpers."""

# ============================================================================
# Imports
# ============================================================================

import io
import json
import sys
from pathlib import Path

import pytest

import di_effect_cli.doctor.runtime.plans as plans

# ============================================================================
# Tests
# ============================================================================


def test_filter_plans_invalid() -> None:
    with pytest.raises(ValueError, match='Invalid plan filter'):
        plans.filter_plans([{'valid': True}], 'nope')


def test_filter_plans_variants() -> None:
    items = [
        {'compatible': True, 'valid': True},
        {'compatible': False, 'valid': True},
        {'compatible': False, 'valid': False},
    ]
    assert len(plans.filter_plans(items, 'ok')) == 1
    assert len(plans.filter_plans(items, 'valid')) == 2
    assert len(plans.filter_plans(items, 'invalid')) == 1
    assert len(plans.filter_plans(items, 'incompatible')) == 1
    assert len(plans.filter_plans(items, 'all')) == 3


def test_load_plan_snapshot_from_stdin(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {'plans': []}
    monkeypatch.setattr(sys, 'stdin', io.StringIO(json.dumps(payload)))
    assert plans.load_plan_snapshot('-') == payload


def test_load_plan_snapshot_rejects_invalid_json(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text('{', encoding='utf-8')
    with pytest.raises(ValueError, match='Invalid JSON'):
        plans.load_plan_snapshot(str(snapshot))


def test_load_plan_snapshot_rejects_non_object(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text('[]', encoding='utf-8')
    with pytest.raises(TypeError, match='Plan snapshot must be a JSON object'):
        plans.load_plan_snapshot(str(snapshot))


def test_load_plan_snapshot_rejects_missing_plans(tmp_path: Path) -> None:
    snapshot = tmp_path / 'snapshot.json'
    snapshot.write_text('{}', encoding='utf-8')
    with pytest.raises(ValueError, match='Plan snapshot missing'):
        plans.load_plan_snapshot(str(snapshot))
