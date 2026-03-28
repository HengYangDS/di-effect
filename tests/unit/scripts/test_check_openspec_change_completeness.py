"""Tests for scripts.checks.check_openspec_change_completeness."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import List

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks.check_openspec_change_completeness import REQUIRED_ARTIFACTS
from scripts.checks.check_openspec_change_completeness import main

# ============================================================================
# Helpers
# ============================================================================


def _patch_common(monkeypatch, tmp_path: Path, captured: List[str], audits) -> None:
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.repo_root',
        lambda: tmp_path,
    )
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.emit_line',
        captured.append,
    )
    monkeypatch.setattr(reporting_module, 'emit_line', captured.append)
    monkeypatch.setattr(
        'scripts.checks.check_openspec_change_completeness.read_active_change_aggregates',
        lambda *_a, **_kw: audits,
    )


def _audit(errors=(), warnings=()):
    return SimpleNamespace(errors=tuple(errors), warnings=tuple(warnings))


# ============================================================================
# Tests
# ============================================================================


def test_main_returns_zero_when_no_active_change_folders(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, ())

    assert main() == 0
    assert captured == ['OpenSpec change completeness skipped: no active change folders found.']


def test_main_returns_zero_when_all_audits_are_clean(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(monkeypatch, tmp_path, captured, (_audit(), _audit()))

    assert main() == 0
    assert captured == ['All 2 active change folder(s) are complete.']


def test_main_emits_warnings_and_fails_on_errors(monkeypatch, tmp_path: Path) -> None:
    captured: List[str] = []
    _patch_common(
        monkeypatch,
        tmp_path,
        captured,
        (
            _audit(
                errors=('openspec/changes/demo: missing required proposal.md',),
                warnings=(
                    'openspec/changes/demo: no design.md (advisory - required for cross-boundary changes)',
                ),
            ),
        ),
    )

    assert main() == 1
    assert captured == [
        '[WARN] openspec/changes/demo: no design.md (advisory - required for cross-boundary changes)',
        '',
        'OpenSpec change completeness check FAILED.',
        '  - openspec/changes/demo: missing required proposal.md',
        '',
        (
            'Each active change folder must contain at least: .openspec.yaml, proposal.md, '
            'tasks.md, one delta spec under specs/<capability>/spec.md, a valid proposal capability contract, '
            'optional dynamic facet metadata that matches the tracked registry, and a synchronized tasks.md status block.'
        ),
    ]


def test_required_artifacts_tuple() -> None:
    assert '.openspec.yaml' in REQUIRED_ARTIFACTS
    assert 'proposal.md' in REQUIRED_ARTIFACTS
    assert 'tasks.md' in REQUIRED_ARTIFACTS
