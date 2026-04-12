"""Tests for scripts.checks.check_governance_kernel_bootstrap."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_governance_kernel_bootstrap as module

# ============================================================================
# Tests
# ============================================================================


def test_main_returns_zero_when_bootstrap_is_valid(monkeypatch) -> None:
    captured = []
    monkeypatch.setattr(module, 'validate_governance_kernel_bootstrap', lambda _root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)

    assert module.main() == 0
    assert captured == ['Governance kernel bootstrap passed.']


def test_main_emits_failure_report(monkeypatch) -> None:
    captured = {}
    monkeypatch.setattr(module, 'validate_governance_kernel_bootstrap', lambda _root: ['issue-a'])
    monkeypatch.setattr(
        module,
        'emit_check_failure_report',
        lambda *args, **kwargs: captured.setdefault('issues', list(kwargs.get('issues', []))),
    )

    assert module.main() == 1
    assert captured['issues'] == ['issue-a']
