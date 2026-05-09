"""Tests for evidence.assumptions."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.evidence.assumptions as mod
from tests._json import load_json_document_file

# ============================================================================
# Tests
# ============================================================================


def test_load_assumptions_existing(tmp_path: Path) -> None:
    path = tmp_path / 'assumptions.json'
    path.write_text('[]', encoding='utf-8')
    result = mod.load_assumptions(path)
    assert result == []


def test_load_assumptions_missing(tmp_path: Path) -> None:
    result = mod.load_assumptions(tmp_path / 'nonexistent.json')
    assert result == []


def test_record_assumption(tmp_path: Path) -> None:
    mod.record_assumption(
        tmp_path,
        context='test context',
        decision='chose A',
        alternatives=['B', 'C'],
        reason='faster',
    )
    path = tmp_path / 'assumptions.json'
    assert path.exists()
    data = load_json_document_file(path)
    assert len(data) == 1
    assert data[0]['decision'] == 'chose A'
    assert isinstance(data[0].get('timestamp'), str)
    assert data[0]['id'].startswith(data[0]['timestamp'])


def test_record_assumption_none_dir() -> None:
    mod.record_assumption(None, context='x', decision='y')
