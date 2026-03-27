"""Tests for scripts.checks.check_markdown_structure."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_markdown_structure

# ============================================================================
# Tests
# ============================================================================


def test_should_skip_structure_checks_for_generated_docs():
    assert (
        check_markdown_structure._should_skip_structure_checks(  # noqa: SLF001
            Path('docs/_generated/quality_tooling_inventory.md')
        )
        is True
    )


def test_should_not_skip_structure_checks_for_authored_docs():
    assert (
        check_markdown_structure._should_skip_structure_checks(  # noqa: SLF001
            Path('docs/guides/reference/runbook-registry.md')
        )
        is False
    )
