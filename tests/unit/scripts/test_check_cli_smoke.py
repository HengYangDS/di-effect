"""Tests for scripts.checks.check_cli_smoke."""

# ============================================================================
# Imports
# ============================================================================

from scripts.checks import check_cli_smoke

# ============================================================================
# Tests
# ============================================================================


def test_should_check_version_accepts_explicit_version_flag():
    output = 'Usage: tool [OPTIONS]\n  --version  Show version and exit.\n'
    assert check_cli_smoke._should_check_version(output)  # noqa: SLF001


def test_should_check_version_rejects_version_toggle_pair():
    output = 'Usage: tool [OPTIONS]\n  --version/--no-version  Toggle check.\n'
    assert not check_cli_smoke._should_check_version(output)  # noqa: SLF001


def test_should_check_version_does_not_match_versions_plural():
    output = 'Usage: tool [OPTIONS]\n  --versions TEXT  Version list.\n'
    assert not check_cli_smoke._should_check_version(output)  # noqa: SLF001
