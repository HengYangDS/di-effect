"""Tests for markdown math formula gate in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_includes_math_formula_gate():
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
    labels = [step['label'] for step in steps]

    assert 'Check markdown math formulas' in by_label
    assert 'Check opaque stage markers' in by_label
    assert 'Check markdown format idempotence' in by_label
    assert labels.index('Check markdown format (mdformat)') < labels.index(
        'Check markdown format idempotence'
    )
    assert labels.index('Check markdown format idempotence') < labels.index(
        'Check markdown math formulas'
    )
    assert labels.index('Check markdown math formulas') < labels.index('Check markdown format')
    assert (
        'scripts.checks.check_markdown_math_formulas'
        in by_label['Check markdown math formulas']['command']
    )
