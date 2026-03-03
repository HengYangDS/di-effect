"""Tests for di_effect_tooling.docs.control_plane."""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path

from di_effect_tooling.docs.control_plane import resolve_repo_path
from di_effect_tooling.docs.control_plane import utc_now_timestamp
from di_effect_tooling.docs.control_plane import utc_today
from di_effect_tooling.docs.control_plane import utc_today_iso

# ============================================================================
# Tests
# ============================================================================


def test_resolve_repo_path_handles_relative_and_absolute(tmp_path: Path):
    relative = resolve_repo_path(tmp_path, 'docs/ssot')
    absolute = resolve_repo_path(tmp_path, str(tmp_path / 'docs' / 'ssot'))
    assert relative == absolute


def test_utc_today_iso_matches_utc_today():
    assert utc_today_iso() == utc_today().isoformat()


def test_utc_now_timestamp_uses_expected_format():
    value = utc_now_timestamp()
    assert re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$', value)
