"""Tests for scripts.generate.generate_resource_registry."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.generate import generate_resource_registry as module
from tests._json import write_json_text_file

# ============================================================================
# Tests
# ============================================================================


def test_load_generated_at_returns_none_for_missing_file(tmp_path: Path):
    assert module._load_generated_at(tmp_path / 'missing.json') is None  # noqa: SLF001


def test_load_generated_at_returns_none_for_invalid_json(tmp_path: Path):
    target = tmp_path / 'registry.json'
    write_json_text_file(target, '{invalid json}\n')

    assert module._load_generated_at(target) is None  # noqa: SLF001


def test_load_generated_at_returns_timestamp_for_valid_mapping(tmp_path: Path):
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

    assert module._load_generated_at(target) == '2026-04-09T00:00:00Z'  # noqa: SLF001
