"""Tests for Mermaid command wiring in scripts._internal.doc_checks."""

# ============================================================================
# Imports
# ============================================================================

from scripts._internal import doc_checks

# ============================================================================
# Tests
# ============================================================================


def test_build_mermaid_command_adds_legacy_gate_for_path_limited_scan():
    command = doc_checks._build_mermaid_command(  # noqa: SLF001
        rel_docs=['docs/README.md'],
        rel_all=['examples/README.md'],
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        path_limited=True,
    )
    assert '--forbid-legacy-neutral-theme' in command
    assert '--root' in command
    assert '.' in command
    assert 'examples/README.md' in command


def test_build_mermaid_command_skips_legacy_gate_for_full_scan():
    command = doc_checks._build_mermaid_command(  # noqa: SLF001
        rel_docs=['docs/README.md'],
        rel_all=['examples/README.md'],
        mermaid_jobs=None,
        mermaid_cache=None,
        mermaid_config=None,
        path_limited=False,
    )
    assert '--forbid-legacy-neutral-theme' not in command
    assert 'docs/README.md' in command


def test_build_doc_check_steps_includes_mermaid_for_path_limited_examples():
    steps = doc_checks._build_doc_check_steps(  # noqa: SLF001
        rel_all=['examples/README.md'],
        rel_docs=[],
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
    mermaid_steps = [step for step in steps if step['label'] == 'Check Mermaid render']
    assert mermaid_steps
    command = mermaid_steps[0]['command']
    assert '--forbid-legacy-neutral-theme' in command
    assert '--root' in command
    assert '.' in command
    assert 'examples/README.md' in command
