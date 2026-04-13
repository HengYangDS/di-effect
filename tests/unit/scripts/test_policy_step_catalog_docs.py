"""Tests for scripts.run.policy.step_catalog_docs helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.repo.policy.step_catalog_docs as step_catalog_docs

# ============================================================================
# Tests
# ============================================================================


def test_build_ssot_metadata_command_keeps_changed_scope_targets():
    command = step_catalog_docs._build_ssot_metadata_command(  # noqa: SLF001
        ['docs/guides/reference/spec-workflow.md'],
    )

    assert command == [
        step_catalog_docs.sys.executable,
        'scripts/checks/check_ssot_metadata.py',
        'docs/guides/reference/spec-workflow.md',
    ]


def test_build_ssot_metadata_command_degrades_root_fallback_to_warn_only_full_scan():
    command = step_catalog_docs._build_ssot_metadata_command(  # noqa: SLF001
        ['docs/architecture', 'docs/guides', 'docs/adr', 'docs/dec', 'docs/planning'],
    )

    assert command == [
        step_catalog_docs.sys.executable,
        'scripts/checks/check_ssot_metadata.py',
        '--all',
        '--warn-only',
    ]


def test_build_markdown_lint_command_uses_scoped_runner():
    command = step_catalog_docs._build_markdown_lint_command(  # noqa: SLF001
        ['docs/guides/reference/spec-workflow.md'],
    )

    assert command == [
        step_catalog_docs.sys.executable,
        '-m',
        'scripts.run.doc_checks_markdown_lint',
        '--cache',
        'docs/guides/reference/spec-workflow.md',
    ]
