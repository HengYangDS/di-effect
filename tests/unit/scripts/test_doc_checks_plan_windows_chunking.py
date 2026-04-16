"""Tests for Windows-safe batching in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_batches_windows_scope_without_expanding(monkeypatch):
    monkeypatch.setattr(doc_checks_plan.os, 'name', 'nt', raising=False)
    monkeypatch.setattr(doc_checks_plan, '_has_codespell', lambda: False)
    monkeypatch.setattr(doc_checks_plan, '_has_vale', lambda: False)
    monkeypatch.setattr(doc_checks_plan, 'require_executable', lambda *_args, **_kwargs: None)

    paths = [
        'docs/studies/vendors/dolphindb/file-{0:03d}.md'.format(index)
        for index in range(doc_checks_plan.MAX_INLINE_DOC_COUNT + 5)
    ]

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=paths,
        rel_docs=paths,
        rel_ssot=[],
        doc_jobs=None,
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        markdown_root=None,
        docs_linkcheck_output=None,
        include_ssot=False,
        include_linkcheck=False,
        path_limited=True,
        ssot_mode='fast',
    )

    markdown_lint_steps = [
        step for step in steps if str(step['label']).startswith('Check markdown lint')
    ]
    markdown_link_steps = [
        step for step in steps if str(step['label']).startswith('Check markdown links')
    ]
    mermaid_steps = [
        step for step in steps if str(step['label']).startswith('Check Mermaid render')
    ]

    assert len(markdown_lint_steps) == 2
    assert len(markdown_link_steps) == 2
    assert len(mermaid_steps) == 2

    assert '--no-globs' in markdown_lint_steps[0]['command']
    assert ':{0}'.format(paths[0]) in markdown_lint_steps[0]['command']
    assert ':{0}'.format(paths[-1]) in markdown_lint_steps[-1]['command']
    assert paths[0] in markdown_link_steps[0]['command']
    assert paths[-1] in markdown_link_steps[-1]['command']
    assert '--forbid-legacy-neutral-theme' in mermaid_steps[0]['command']
    assert '.' in mermaid_steps[0]['command']
    assert paths[0] in mermaid_steps[0]['command']
    assert paths[-1] in mermaid_steps[-1]['command']
