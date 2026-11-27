"""Tests for resource scan target scoping."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_cli.resources.targets as targets

# ============================================================================
# Tests
# ============================================================================


def test_targets_file_adds_existing_entries_once_after_direct_paths(tmp_path: Path) -> None:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs/a.md").write_text("x", encoding="utf-8")
    (tmp_path / "b.md").write_text("x", encoding="utf-8")
    absolute = tmp_path / "b.md"
    listing = tmp_path / "targets.txt"
    listing.write_text(
        f"docs/a.md\n\n  b.md  \nmissing.md\ndocs/a.md\n{absolute}\n", encoding="utf-8"
    )
    before = listing.read_bytes()

    merged = targets.merge_target_paths(
        tmp_path, [Path("b.md"), Path("b.md"), Path("gone.md")], Path("targets.txt")
    )

    assert merged == [Path("b.md"), Path("gone.md"), Path("docs/a.md"), absolute]
    assert listing.read_bytes() == before


def test_targets_file_is_optional_and_may_be_absent(tmp_path: Path) -> None:
    assert targets.merge_target_paths(tmp_path, None, tmp_path / "absent.txt") == []
    assert targets.merge_target_paths(tmp_path, [Path("x")], None) == [Path("x")]
    assert list(tmp_path.iterdir()) == []
