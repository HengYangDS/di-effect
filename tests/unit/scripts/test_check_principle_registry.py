"""Tests for scripts.checks.check_principle_registry."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_principle_registry as module

# ============================================================================
# Tests
# ============================================================================


def test_main_returns_zero_when_registry_is_valid(monkeypatch) -> None:
    captured = []
    monkeypatch.setattr(module, 'validate_governance_principle_registry', lambda _root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == ['Governance principle registry passed.']


def test_main_emits_failure_report(monkeypatch) -> None:
    captured = {}
    monkeypatch.setattr(module, 'validate_governance_principle_registry', lambda _root: ['issue-a'])
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda *args, **kwargs: captured.setdefault('issues', list(kwargs.get('issues', []))),
    )

    assert module.main() == 1
    assert captured['issues'] == ['issue-a']
