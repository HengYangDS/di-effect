"""Tests for scripts.run.run_agentic_mermaid_ci_gate."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.run import run_agentic_mermaid_ci_gate

# ============================================================================
# Tests
# ============================================================================


def test_resolve_diff_refs_prefers_explicit(monkeypatch):
    monkeypatch.setenv('CI_MERGE_REQUEST_DIFF_BASE_SHA', 'env-base')
    monkeypatch.setenv('CI_COMMIT_SHA', 'env-head')
    base, head = run_agentic_mermaid_ci_gate._resolve_diff_refs(  # noqa: SLF001
        base='explicit-base',
        head='explicit-head',
    )
    assert base == 'explicit-base'
    assert head == 'explicit-head'


def test_resolve_diff_refs_uses_ci_environment(monkeypatch):
    monkeypatch.setenv('CI_MERGE_REQUEST_DIFF_BASE_SHA', 'mr-base')
    monkeypatch.setenv('CI_COMMIT_SHA', 'commit-head')
    base, head = run_agentic_mermaid_ci_gate._resolve_diff_refs(  # noqa: SLF001
        base=None,
        head=None,
    )
    assert base == 'mr-base'
    assert head == 'commit-head'


def test_select_scope_paths_filters_supported_markdown_scope(tmp_path):
    root = tmp_path
    docs_file = root / 'docs' / 'a.md'
    examples_file = root / 'examples' / 'b.md'
    readme_file = root / 'README.md'
    outside_file = root / 'src' / 'c.md'
    txt_file = root / 'docs' / 'ignore.txt'
    for path in [docs_file, examples_file, readme_file, outside_file, txt_file]:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('content\n', encoding='utf-8')

    selected = run_agentic_mermaid_ci_gate._select_scope_paths(  # noqa: SLF001
        root=root,
        candidates=[docs_file, examples_file, readme_file, outside_file, txt_file, docs_file],
    )
    assert selected == ['README.md', 'docs/a.md', 'examples/b.md']


def test_build_pipeline_command_has_fast_gate_flags():
    command = run_agentic_mermaid_ci_gate._build_pipeline_command(  # noqa: SLF001
        compare_root=Path('.'),
        compare_cache=True,
        max_warnings=0,
        run_workflow=True,
        workflow_skip_likec4=True,
        scope=['docs/a.md'],
    )
    assert 'scripts.run.run_agentic_mermaid_pipeline' in command
    assert '--run-workflow' in command
    assert '--workflow-skip-likec4' in command
    assert '--fail-on-pending' in command
    assert '--compare-cache' in command
    assert 'docs/a.md' in command
