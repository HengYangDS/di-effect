"""Tests for shared runtime hooks in scripts.run.doc_checks_plan."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import doc_checks_plan

# ============================================================================
# Tests
# ============================================================================


def test_has_vale_delegates_to_shared_runtime(monkeypatch):
    calls = []

    def _runtime() -> bool:
        calls.append('called')
        return True

    monkeypatch.setattr(doc_checks_plan, 'has_vale_runtime', _runtime)

    assert doc_checks_plan._has_vale() is True  # noqa: SLF001
    assert calls == ['called']


def test_build_doc_check_steps_includes_vale_step_when_runtime_available(monkeypatch):
    monkeypatch.setattr(doc_checks_plan, '_has_codespell', lambda: False)
    monkeypatch.setattr(doc_checks_plan, '_has_vale', lambda: True)

    steps = doc_checks_plan.build_doc_check_steps(
        rel_all=['README.md'],
        rel_docs=['README.md'],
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
    labels = [step['label'] for step in steps]
    commands = {step['label']: step['command'] for step in steps}

    assert 'Check prose lint (vale)' in labels
    assert 'scripts.run.run_vale' in commands['Check prose lint (vale)']
    assert '--include-ssot' in commands['Check prose lint (vale)']
    assert 'README.md' in commands['Check prose lint (vale)']
