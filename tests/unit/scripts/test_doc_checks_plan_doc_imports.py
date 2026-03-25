"""Tests for doc import gate wiring in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_includes_doc_import_gate():
    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=['docs/README.md'],
        rel_docs=['docs/README.md'],
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root='.',
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )
    by_label = {step['label']: step for step in steps}

    assert 'Check doc imports' in by_label
    assert 'scripts.checks.check_doc_imports' in by_label['Check doc imports']['command']
