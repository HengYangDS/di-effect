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


def test_build_doc_check_steps_includes_active_doc_contract_checks(monkeypatch):
    monkeypatch.setattr(doc_checks_plan, '_has_codespell', lambda: False)
    monkeypatch.setattr(doc_checks_plan, '_has_vale', lambda: False)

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

    assert 'Check public import contracts' in labels
    assert 'Check active doc OpenSpec links' in labels
    assert (
        'scripts.checks.check_public_import_contracts' in commands['Check public import contracts']
    )
    assert (
        'scripts.checks.check_active_doc_spec_links' in commands['Check active doc OpenSpec links']
    )
