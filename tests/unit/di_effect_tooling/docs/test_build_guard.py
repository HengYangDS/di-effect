"""Tests for docs-build copy-source path guarding."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.build.guard as build_guard

# ============================================================================
# Tests
# ============================================================================


def test_resolve_copy_source_disables_default_when_estimate_hits_limit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(build_guard, '_path_max', lambda _path: 128)
    monkeypatch.setattr(build_guard, '_estimate_sources_path_len', lambda *_args: 128)

    result = build_guard.resolve_copy_source(
        True,
        True,
        source_dir=Path('docs'),
        output_dir=Path('var/artifacts/docs/html'),
    )

    assert result == (False, True, 128, 128)


def test_resolve_copy_source_keeps_explicit_override(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []

    monkeypatch.setattr(
        build_guard,
        '_path_max',
        lambda _path: calls.append('path_max') or 128,
    )

    result = build_guard.resolve_copy_source(
        True,
        False,
        source_dir=Path('docs'),
        output_dir=Path('var/artifacts/docs/html'),
    )

    assert result == (True, False, None, None)
    assert calls == []
