"""Tests for packaged resource catalog generation helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.repo.resource.catalog.artifacts as module
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_generated_at_returns_none_for_missing_file(tmp_path: Path) -> None:
    assert module.load_generated_at(tmp_path / 'missing.json') is None


def test_load_generated_at_returns_none_for_invalid_json(tmp_path: Path) -> None:
    target = tmp_path / 'registry.json'
    write_json_text_file(target, '{invalid json}\n')

    assert module.load_generated_at(target) is None


def test_load_generated_at_returns_timestamp_for_valid_mapping(tmp_path: Path) -> None:
    target = tmp_path / 'registry.json'
    target.write_text(
        '\n'.join(
            (
                '{',
                '  "generated_at": "2026-04-09T00:00:00Z",',
                '  "resources": []',
                '}',
            )
        )
        + '\n',
        encoding='utf-8',
    )

    assert module.load_generated_at(target) == '2026-04-09T00:00:00Z'
