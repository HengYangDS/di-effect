"""Tests for DocOS semantic-audit governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.registry.semantic_audit as module
from tests._namespace import TestNamespace
from tests._tooling_output_capture import capture_issue_check_calls

# ============================================================================
# Tests
# ============================================================================


def test_run_emits_semantic_audit_report(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = {
        'findings': {
            'registry': ['registry bad'],
            'relation': [],
            'ledger': [],
            'freshness': [],
            'uniqueness': [],
        }
    }
    monkeypatch.setattr(module, 'repo_root', lambda: Path('/repo'))
    monkeypatch.setattr(module, 'generate_semantic_audit_report', lambda *_args, **_kwargs: payload)
    calls = capture_issue_check_calls(monkeypatch, module)

    exit_code = module.run(
        TestNamespace(
            registry='docs/_meta/registry.toml',
            governance_config='.config/tooling/docs/governance.toml',
            report='var/reports/docos/semantic-audit.md',
        )
    )

    assert exit_code == 1
    title, subject, kwargs = calls[0]
    assert title == 'DocOS semantic audit'
    assert subject.as_posix() == 'var/reports/docos/semantic-audit.md'
    assert kwargs['rows'] == (
        ('Report', 'var/reports/docos/semantic-audit.md'),
        ('Registry', 'docs/_meta/registry.toml'),
    )
    assert kwargs['collect_issues'](subject) == ['registry: registry bad']
