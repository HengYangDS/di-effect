"""Tests for scripts.checks.check_test_layout."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_test_layout as module

# ============================================================================
# Tests
# ============================================================================


def test_main_skips_when_tests_directory_is_missing(monkeypatch, tmp_path):
    messages = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Test layout skipped: tests/ directory not found.']
