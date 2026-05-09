"""Tests for Windows-safe batching in ``di_effect_tooling.docs.checks``."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.checks._catalog
import di_effect_tooling.docs.checks.content
import di_effect_tooling.docs.checks.scope
from di_effect_tooling.docs.checks.planning import build_doc_check_steps

# ============================================================================
# Tests
# ============================================================================


def test_build_doc_check_steps_batches_windows_scope_without_expanding(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(di_effect_tooling.docs.checks.scope.os, 'name', 'nt', raising=False)
    monkeypatch.setattr(di_effect_tooling.docs.checks.content, '_has_codespell', lambda: False)
    monkeypatch.setattr(
        di_effect_tooling.docs.checks.content.vale_runtime,
        'has_vale',
        lambda: False,
    )

    paths = [
        f'docs/studies/vendors/dolphindb/file-{index:03d}.md'
        for index in range(di_effect_tooling.docs.checks._catalog._MAX_INLINE_DOC_COUNT + 5)
    ]

    steps = build_doc_check_steps(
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

    assert '--cache' in markdown_lint_steps[0]['command']
    assert ':' + paths[0] in markdown_lint_steps[0]['command']
    assert ':' + paths[-1] in markdown_lint_steps[-1]['command']
    assert paths[0] in markdown_link_steps[0]['command']
    assert paths[-1] in markdown_link_steps[-1]['command']
    assert '--forbid-inline-neutral-theme' in mermaid_steps[0]['command']
    assert '.' in mermaid_steps[0]['command']
    assert paths[0] in mermaid_steps[0]['command']
    assert paths[-1] in mermaid_steps[-1]['command']


def test_scope_touches_repo_guidance_preserves_dot_prefixed_prefixes() -> None:
    assert (
        di_effect_tooling.docs.checks.scope.scope_touches_repo_guidance(
            ['config/tooling/docs.md'],
            exact_paths=[],
            prefixes=['.config/'],
        )
        is False
    )
    assert (
        di_effect_tooling.docs.checks.scope.scope_touches_repo_guidance(
            ['./.config/tooling/docs.md'],
            exact_paths=[],
            prefixes=['.config/'],
        )
        is True
    )
