"""Tests for naming-related wiring in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_includes_filename_casing_for_repo_markdown_scope():
    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=['AGENTS.md'],
        rel_docs=[],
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

    assert by_label['Check doc filename casing']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_filename_casing',
        'AGENTS.md',
    ]
    assert 'Check doc naming' not in by_label


def test_build_doc_check_steps_includes_doc_naming_for_docs_scope():
    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=['docs/operations/release/CHANGELOG.md'],
        rel_docs=['docs/operations/release/CHANGELOG.md'],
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

    assert by_label['Check doc naming']['command'] == [
        doc_checks_plan.sys.executable,
        '-m',
        'scripts.checks.check_doc_naming',
        '--root',
        'docs',
        'docs/operations/release/CHANGELOG.md',
    ]
