"""Tests for evidence.location."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.evidence.location as mod

# ============================================================================
# Tests
# ============================================================================


def test_validate_evidence_options_both_raises() -> None:
    with pytest.raises(mod.typer.BadParameter):
        mod.validate_evidence_options(evidence_dir='/tmp/x', evidence_tag='tag')


def test_validate_evidence_options_neither_ok() -> None:
    mod.validate_evidence_options(evidence_dir=None, evidence_tag=None)


def test_validate_evidence_options_dir_only_ok() -> None:
    mod.validate_evidence_options(evidence_dir='/tmp/x', evidence_tag=None)


def test_validate_evidence_options_tag_only_ok() -> None:
    mod.validate_evidence_options(evidence_dir=None, evidence_tag='my-tag')


def test_resolve_evidence_dir_explicit(tmp_path: Path) -> None:
    result = mod.resolve_evidence_dir(tmp_path, str(tmp_path / 'ev'), None)
    assert result == tmp_path / 'ev'


def test_resolve_evidence_dir_with_tag(tmp_path: Path) -> None:
    result = mod.resolve_evidence_dir(tmp_path, None, 'my-tag')
    assert result is not None
    assert 'my-tag' in str(result)


def test_resolve_evidence_dir_none(tmp_path: Path) -> None:
    result = mod.resolve_evidence_dir(tmp_path, None, None)
    assert result is None or isinstance(result, Path)


def test_assumptions_path_with_dir(tmp_path: Path) -> None:
    result = mod.assumptions_path(tmp_path)
    assert result.name == 'assumptions.json'
    assert result.parent == tmp_path


def test_assumptions_path_none() -> None:
    result = mod.assumptions_path(None)
    assert result is None
