"""Shared assertions for policy-check CLI report tests.

Boundary: test-only reporting protocol helpers for policy-check CLI surfaces.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

import pytest

import di_effect_tooling.cli.reporting.checks.rendering as rendering_module
import di_effect_tooling.cli.reporting.checks.report as reporting_module
from di_effect_compat.runtime.attrs import evolve
from tests._tooling_reporting_support import capture_emit_lines

# ============================================================================
# Test Data
# ============================================================================

ReportRecord = Tuple[str, Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


def capture_lines(monkeypatch: pytest.MonkeyPatch) -> List[str]:
    """Capture emitted one-line check output."""
    return capture_emit_lines(monkeypatch, reporting_module)


def capture_reports(monkeypatch: pytest.MonkeyPatch) -> List[ReportRecord]:
    """Capture emitted structured reports."""
    reports: List[ReportRecord] = []
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )
    return reports


def patch_fingerprint_cache_hit(
    monkeypatch: pytest.MonkeyPatch,
    target: object,
    *,
    attr: str = 'run_fingerprint_issue_check',
) -> List[str]:
    """Patch a policy-check fingerprint runner to emit one cache-hit line."""
    messages: List[str] = []
    monkeypatch.setattr(
        target,
        attr,
        lambda **kwargs: messages.append(f'{kwargs["title"]} skipped: cache hit.') or 0,
    )
    return messages


def patch_main_check(monkeypatch: pytest.MonkeyPatch, module: object, **changes: object) -> object:
    """Patch one module's canonical ``main`` check declaration."""
    return patch_declared_check(monkeypatch, module, 'main', **changes)


def patch_declared_check(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    check_attr: str,
    *,
    entrypoint_attr: Optional[str] = None,
    **changes: object,
) -> object:
    """Patch one check declaration and its bound entrypoint alias."""
    patched = evolve(getattr(module, check_attr), **changes)
    monkeypatch.setattr(module, check_attr, patched)
    if entrypoint_attr is not None:
        monkeypatch.setattr(module, entrypoint_attr, patched)
    return patched


def assert_failure_report(
    reports: List[ReportRecord],
    module: object,
    issues: List[str],
    *,
    hint: Optional[str] = None,
    issue_title: str = 'Issues',
    require_sections: bool = False,
    rows: Sequence[Tuple[str, object]] = (),
) -> None:
    """Assert a single standard check-failure report."""
    check = _declared_check(module)
    expected_title = _expected_check_title(module, check)
    expected_hint = hint if hint is not None else _expected_check_hint(module, check)
    render_kwargs = {'issues': issues, 'issue_title': issue_title, 'rows': rows}
    if expected_hint is not None:
        render_kwargs['hint'] = expected_hint
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(expected_title, **render_kwargs)
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == expected_title
    if require_sections:
        assert isinstance(kwargs['report_sections'], list)
        assert kwargs['report_sections']


def assert_usage_report(reports: List[ReportRecord], module: object) -> None:
    """Assert a single standard check-usage report."""
    check = _declared_check(module)
    expected_title = _expected_check_title(module, check)
    assert len(reports) == 1
    assert reports[0][1]['report_type'] == 'check_usage'
    assert reports[0][1]['report_title'] == expected_title


# ============================================================================
# Private Helpers
# ============================================================================


def _expected_check_title(module: object, check: object) -> Optional[str]:
    """Return the check title using the same precedence as RootIssueCheck."""
    module_title = getattr(module, 'CHECK_TITLE', None)
    if module_title is not None:
        return module_title
    if check is None:
        return None
    title_provider = getattr(check, 'title_provider', None)
    if title_provider is not None:
        return title_provider()
    return getattr(check, 'title', None)


def _expected_check_hint(module: object, check: object) -> Optional[str]:
    """Return the check hint using the same precedence as RootIssueCheck."""
    module_hint = getattr(module, 'CHECK_HINT', None)
    if module_hint is not None:
        return module_hint
    if check is None:
        return None
    hint_provider = getattr(check, 'hint_provider', None)
    if hint_provider is not None:
        return hint_provider()
    return getattr(check, 'hint', None)


def _declared_check(module: object) -> object:
    """Return the canonical check declaration exposed by one test module."""
    for attr in ('main', '_CHECK'):
        check = getattr(module, attr, None)
        if check is not None:
            return check
    return None
