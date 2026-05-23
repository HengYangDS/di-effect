"""Tests for OpenSpec artifact-path cache helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.openspec_change.surface.artifact_paths.cache as cache_module

# ============================================================================
# Tests
# ============================================================================


def test_compute_fingerprint_changes_when_governed_input_changes(tmp_path: Path) -> None:
    doc_path = tmp_path / 'docs' / 'contract.md'
    doc_path.parent.mkdir(parents=True, exist_ok=True)
    doc_path.write_text('canonical path\n', encoding='utf-8')

    first = cache_module.compute_fingerprint(tmp_path)

    doc_path.write_text('canonical path updated\n', encoding='utf-8')

    second = cache_module.compute_fingerprint(tmp_path)

    assert first is not None
    assert second is not None
    assert first != second


def test_compute_fingerprint_is_worktree_neutral(tmp_path: Path) -> None:
    first = tmp_path / 'first'
    second = tmp_path / 'second'
    for root in (first, second):
        doc_path = root / 'docs' / 'contract.md'
        doc_path.parent.mkdir(parents=True)
        doc_path.write_text('canonical path\n', encoding='utf-8')

    assert cache_module.compute_fingerprint(first) == cache_module.compute_fingerprint(second)
