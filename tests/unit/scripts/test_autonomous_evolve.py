"""Tests for scripts.maintenance.autonomous_evolve."""

# ============================================================================
# Imports
# ============================================================================

from scripts.maintenance import autonomous_evolve

# ============================================================================
# Tests
# ============================================================================


def test_sync_steps_exclude_doc_mutation_when_docs_disabled():
    steps = autonomous_evolve._sync_steps(include_docs=False)  # noqa: SLF001
    names = {str(step.get('name', '')) for step in steps}

    assert 'auto_optimize_docs' not in names
    assert 'style_opportunity_autopilot' not in names
    assert 'fix_doc_format' not in names
    assert 'update_design_doc_counts' not in names


def test_sync_steps_keep_doc_mutation_when_docs_enabled():
    steps = autonomous_evolve._sync_steps(include_docs=True)  # noqa: SLF001
    names = {str(step.get('name', '')) for step in steps}

    assert 'auto_optimize_docs' in names
    assert 'style_opportunity_autopilot' in names
    assert 'fix_doc_format' in names
    assert 'update_design_doc_counts' in names
