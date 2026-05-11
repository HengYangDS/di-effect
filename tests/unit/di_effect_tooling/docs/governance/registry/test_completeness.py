"""Tests for registry-completeness governance runtime."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.docs.governance.registry.completeness as module
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.support.reporting import capture_issue_check_calls

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_failure_report_when_registry_entries_are_incomplete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    issues = ["a.md: missing fields ['authority', 'render', 'portal']"]

    monkeypatch.setattr(module, 'check_registry_completeness', lambda path: issues)
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = module.run(TestNamespace(registry='docs/_meta/registry.toml'))

    assert exit_code == 1
    assert len(calls) == 1
    title, subject, kwargs = calls[0]
    assert title == 'Registry completeness'
    assert subject.as_posix() == 'docs/_meta/registry.toml'
    assert kwargs['rows'] == (('Registry', 'docs/_meta/registry.toml'),)
    assert tuple(kwargs['collect_issues'](subject)) == tuple(issues)
    assert (
        kwargs['hint']
        == 'add knowledge_class, authority, render, and portal to every registry entry'
    )


def test_run_emits_success_when_registry_entries_are_complete(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(module, 'check_registry_completeness', lambda path: [])
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = module.run(TestNamespace(registry='docs/_meta/registry.toml'))

    assert exit_code == 0
    assert len(calls) == 1
    title, subject, kwargs = calls[0]
    assert title == 'Registry completeness'
    assert tuple(kwargs['collect_issues'](subject)) == ()
